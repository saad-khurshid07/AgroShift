"""Owner-only generation and short-lived, read-only redacted snapshots."""
from datetime import timedelta
from hashlib import sha256
from secrets import token_urlsafe

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter

from .field_report import build
from .models import ReportShare
from .views import owned_run, archive_reason
from .algorithms.catalog import crops

HEADERS = {'Cache-Control':'private, no-store', 'Referrer-Policy':'no-referrer'}


def digest(token):
    return sha256(token.encode()).hexdigest()


class FieldReport(APIView):
    def report(self, request, pk, public):
        run = owned_run(request.user, pk)
        crop = request.query_params.get('crop')
        if crop not in crops():
            return Response({'detail':'Unsupported crop'}, status=400)
        if run.baseline_id or run.state not in ('ready','partial') or archive_reason(run):
            return Response({'detail':'Refresh the baseline comparison.'},status=409)
        data = build(run,crop,public)
        if public:
            token = token_urlsafe(32)
            expires = timezone.now()+timedelta(hours=24)
            share = ReportShare.objects.create(run=run, digest=digest(token), expires=expires, payload=data)
            return Response(dict(id=share.pk,token=token,expires=expires),status=201,headers=HEADERS)
        return Response(data,headers=HEADERS)

    @extend_schema(parameters=[OpenApiParameter('crop', str, required=True)],responses=dict)
    def get(self, request, pk):
        return self.report(request,pk,False)

    @extend_schema(parameters=[OpenApiParameter('crop', str, required=True)], request=None,responses={201:dict})
    def post(self, request, pk):
        return self.report(request,pk,True)


class Shares(APIView):
    @extend_schema(responses=dict)
    def get(self, request, pk):
        run = owned_run(request.user,pk)
        active = ReportShare.objects.filter(run=run,expires__gt=timezone.now())
        return Response([dict(id=s.pk,crop=s.payload['crop'],expires=s.expires) for s in active],headers=HEADERS)


class Revoke(APIView):
    @extend_schema(responses={204:None})
    def delete(self,request,pk):
        get_object_or_404(ReportShare,pk=pk,run__field__farm__owner=request.user).delete()
        return Response(status=204)


class ReadShare(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=dict,responses=dict)
    def post(self, request):
        token = request.data.get('token') if isinstance(request.data,dict) else None
        if not isinstance(token,str) or len(token)!=43:
            return Response(status=404)
        share=get_object_or_404(ReportShare,digest=digest(token),expires__gt=timezone.now())
        return Response({**share.payload,'expires':share.expires},headers=HEADERS)
