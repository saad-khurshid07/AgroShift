import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.http import StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import Throttled
from rest_framework.response import Response
from rest_framework.views import APIView

from coreui.views import owned_field
from rest_framework.throttling import UserRateThrottle
from . import provider
from .language import LANGS
from .models import Conversation, Message
from .service import respond



class ProbeResult(serializers.Serializer):
    configured = serializers.BooleanField()
    success = serializers.BooleanField()


class ProbeThrottle(UserRateThrottle):
    scope = "chat_probe"
    rate = "2/min"


class Health(APIView):
    """Authenticated, explicit diagnostic. No field, key or model output is returned."""
    throttle_classes = [ProbeThrottle]

    @extend_schema(responses=ProbeResult)
    def get(self, request):
        success = provider.probe() == "ready"
        return Response({"configured": provider.configured(), "success": success},
                        headers={"Cache-Control": "no-store"})

    def head(self, request):
        return Response(status=204)


class ThreadSerializer(serializers.ModelSerializer):
    variant = serializers.ChoiceField(choices=["current", "water_saver", "soil_builder"], default="current")

    class Meta:
        model = Conversation
        fields = ("id", "variant", "created")


class Turn(serializers.Serializer):
    text = serializers.CharField(max_length=600)
    language = serializers.ChoiceField(choices=LANGS)
    request_id = serializers.UUIDField()


class Saved(serializers.ModelSerializer):
    class Meta:
        model = Message
        exclude = ("conversation",)


class History(ThreadSerializer):
    messages = Saved(many=True, read_only=True)

    class Meta(ThreadSerializer.Meta):
        fields = ThreadSerializer.Meta.fields + ("messages",)


def owned(request, pk):
    return get_object_or_404(Conversation.objects.select_related("field__farm"), pk=pk,
                             field__farm__owner=request.user)


class Threads(APIView):
    @extend_schema(responses=ThreadSerializer(many=True))
    def get(self, request, pk):
        rows = Conversation.objects.filter(field=owned_field(request.user, pk)).order_by("-created")
        return Response(ThreadSerializer(rows, many=True).data)

    @extend_schema(request=ThreadSerializer, responses={201: ThreadSerializer})
    def post(self, request, pk):
        form = ThreadSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        form.save(field=owned_field(request.user, pk))
        return Response(form.data, status=201)


class Detail(APIView):
    @extend_schema(responses=History)
    def get(self, request, pk):
        thread = owned(request, pk)
        thread.messages.filter(status="pending", created__lt=timezone.now() - timedelta(minutes=2)).update(
            status="error", answer="Delivery interrupted. Please try again.")
        return Response(History(thread).data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        owned(request, pk).delete()
        return Response(status=204)


def delivery(message):
    """The terminal record survives even when the browser stops reading."""
    def event(name, data):
        return f"event: {name}\ndata: {json.dumps(data)}\n\n"

    def events():
        for start in range(0, len(message.answer), 24):
            yield event("delta", message.answer[start:start + 24])
        for citation in message.citations:
            yield event("citation", citation)
        yield event("done", Saved(message).data)

    return StreamingHttpResponse(events(), content_type="text/event-stream",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


class Send(APIView):
    @extend_schema(request=Turn, responses={(200, "text/event-stream"): str})
    def post(self, request, pk):
        form = Turn(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        thread = owned(request, pk)
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            old = thread.messages.filter(request_id=data["request_id"]).first()
            if old:
                if old.status == "pending" and old.created < timezone.now() - timedelta(minutes=2):
                    old.status = "error"
                    old.answer = "Delivery interrupted. Please try again."
                    old.save(update_fields=["status", "answer"])
                if (old.question != data["text"] or old.language != data["language"] or old.status == "pending"):
                    return Response({"detail": "Request in progress or identifier reused."}, status=409)
                return delivery(old)
            now = timezone.now()
            turns = Message.objects.filter(conversation__field__farm__owner=request.user)
            if turns.filter(created__gt=now - timedelta(minutes=1)).count() >= 6 or (
                    turns.filter(created__gt=now - timedelta(days=1)).count() >= 60):
                raise Throttled()
            # Keep a second cost guard across conversation deletions on this worker.
            for seconds, limit in ((60, 6), (86400, 60)):
                key = f"chat:{request.user.pk}:{seconds}:{int(now.timestamp()) // seconds}"
                cache.add(key, 0, seconds)
                if cache.incr(key) > limit:
                    raise Throttled()
            message = thread.messages.create(request_id=data["request_id"], question=data["text"],
                                             language=data["language"], status="pending", answer="")
        message.status, message.answer, message.citations = respond(thread, message.question, message.language)
        if not Message.objects.filter(pk=message.pk, status="pending").update(status=message.status, answer=message.answer,
                                                            citations=message.citations):
            return Response(status=404)
        return delivery(message)
