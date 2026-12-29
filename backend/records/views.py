from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from coreui.views import owned_field
from .models import FarmRecord


class Entry(serializers.ModelSerializer):
    currency = serializers.ChoiceField(choices=["PKR"], default="PKR")

    class Meta:
        model = FarmRecord
        exclude = ("field", "created")

    def validate(self, attrs):
        attrs.pop("currency", None)
        def value(key):
            return attrs.get(key, getattr(self.instance, key, None))

        kind, amount = value("type"), value("amount")
        if self.instance and kind != self.instance.type:
            raise serializers.ValidationError("Record type cannot change.")
        if kind in ("cost", "sale", "price"):
            if amount is None or amount <= 0:
                raise serializers.ValidationError({"amount": "Enter a positive PKR amount."})
        elif amount is not None:
            raise serializers.ValidationError({"amount": "Only financial entries accept amounts."})
        if bool(value("unit")) != (kind == "price"):
            raise serializers.ValidationError({"unit": "Specify a unit only for manual prices."})
        if value("done") and kind != "task":
            raise serializers.ValidationError({"done": "Only tasks can be completed."})
        return attrs


class Dates(serializers.Serializer):
    start = serializers.DateField(required=False)
    end = serializers.DateField(required=False)

    def validate(self, data):
        if data.get("start", date.min) > data.get("end", date.max):
            raise serializers.ValidationError({"end": "End date precedes start date."})
        return data


def ledger(request, pk):
    form = Dates(data=request.query_params)
    form.is_valid(raise_exception=True)
    dates = form.validated_data
    rows = FarmRecord.objects.filter(field=owned_field(request.user, pk)).exclude(type="price")
    if "start" in dates:
        rows = rows.filter(date__gte=dates["start"])
    if "end" in dates:
        rows = rows.filter(date__lte=dates["end"])
    return rows


class Records(APIView):
    @extend_schema(parameters=[Dates], responses=Entry(many=True))
    def get(self, request, pk):
        return Response(Entry(ledger(request, pk), many=True).data)

    @extend_schema(request=Entry, responses={201: Entry})
    def post(self, request, pk):
        field = owned_field(request.user, pk)
        form = Entry(data=request.data)
        form.is_valid(raise_exception=True)
        form.save(field=field)
        return Response(form.data, status=201)


class Detail(APIView):
    def entry(self, request, pk):
        return get_object_or_404(FarmRecord, pk=pk, field__farm__owner=request.user)

    @extend_schema(responses=Entry)
    def get(self, request, pk):
        return Response(Entry(self.entry(request, pk)).data)

    @extend_schema(request=Entry, responses=Entry)
    def patch(self, request, pk):
        form = Entry(self.entry(request, pk), data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        form.save()
        return Response(form.data)

    @extend_schema(responses={204: None})
    def delete(self, request, pk):
        self.entry(request, pk).delete()
        return Response(status=204)


class Summary(APIView):
    @extend_schema(parameters=[Dates], responses=dict)
    def get(self, request, pk):
        totals = ledger(request, pk).aggregate(
            sales=Sum("amount", filter=Q(type="sale"), default=Decimal(0)),
            costs=Sum("amount", filter=Q(type="cost"), default=Decimal(0)))
        totals["profit"] = totals["sales"] - totals["costs"]
        return Response({"currency": "PKR", **{k: format(v, ".2f") for k, v in totals.items()}})


class Market(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        field = owned_field(request.user, pk)
        today = timezone.localdate(timezone=ZoneInfo(field.farm.timezone))
        months = {}
        for offset in reversed(range(6)):
            year, month = divmod(today.year * 12 + today.month - 1 - offset, 12)
            months[date(year, month + 1, 1)] = Decimal(0)
        rows = FarmRecord.objects.filter(field=field)
        for day, amount in rows.filter(type="sale", date__range=(min(months), today)).values_list("date", "amount"):
            months[day.replace(day=1)] += amount
        prices = Entry(rows.filter(type="price"), many=True).data
        return Response({"source": "Manual", "currency": "PKR", "as_of": today,
                         "official_url": "https://pitb.gov.pk/amis",
                         "own_sales": [{"month": day.strftime("%Y-%m"), "amount": format(value, ".2f")}
                                       for day, value in months.items()],
                         "prices": [dict(row, origin="manual") for row in prices]})
