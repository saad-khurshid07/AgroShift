"""Field-owned, immutable estimates separate from actual journal entries."""
import math
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from rotation.views import archive_reason
from rotation.models import RotationRun
from .views import owned_field
from .models import Estimate, FarmRecord
from .profit import calculate, SUPPORTED


class Number(serializers.FloatField):
    def to_internal_value(self, data):
        n=super().to_internal_value(data)
        if isinstance(data,bool) or not math.isfinite(n):
            raise serializers.ValidationError('A finite number is required.')
        return n


class CropInput(serializers.Serializer):
    crop=serializers.ChoiceField(choices=SUPPORTED)
    yield_kg=Number(min_value=0,max_value=1000000)
    sensitivity=Number(min_value=0,max_value=1)
    price=Number(min_value=0,max_value=1e9)
    kg_per_unit=Number(min_value=.001,max_value=1e6)
    cost=Number(min_value=0,max_value=1e10)
    cost_id=serializers.UUIDField(required=False)
    quote_id=serializers.UUIDField(required=False)


class Weights(serializers.Serializer):
    profit=Number(min_value=0,max_value=100)
    water=Number(min_value=0,max_value=100)
    soil=Number(min_value=0,max_value=100)


class Inputs(serializers.Serializer):
    run=serializers.UUIDField()
    date=serializers.DateField()
    area=Number(min_value=.01,max_value=1e6)
    items=CropInput(many=True,allow_empty=False,max_length=len(SUPPORTED))
    price_pct=Number(min_value=-100,max_value=100,default=0)
    cost_pct=Number(min_value=-100,max_value=100,default=0)
    yield_pct=Number(min_value=-100,max_value=100,default=0)
    hot=serializers.BooleanField(default=False)
    dry=serializers.BooleanField(default=False)
    rank=serializers.BooleanField(default=False)
    weights=Weights(required=False)
    save=serializers.BooleanField(default=False)

    def validate(self, data):
        items=data['items']
        if len({v['crop'] for v in items})!=len(items):
            raise serializers.ValidationError('Duplicate crop')
        ids=[v['cost_id'] for v in items if v.get('cost_id')]
        if len(set(ids))!=len(ids):
            raise serializers.ValidationError('Allocate each cost record only once.')
        if data['rank'] and not sum(data.get('weights',{}).values()):
            raise serializers.ValidationError('Choose at least one positive ranking weight.')
        return data


class Estimates(APIView):
    @extend_schema(responses=dict)
    def get(self,request,pk):
        field=owned_field(request.user,pk)
        rows=Estimate.objects.filter(run__field=field).order_by('-created')
        return Response([dict(id=x.pk,created=x.created,**x.payload) for x in rows])

    @extend_schema(request=Inputs,responses=dict)
    def post(self,request,pk):
        field=owned_field(request.user,pk)
        form=Inputs(data=request.data)
        form.is_valid(raise_exception=True)
        args=form.validated_data
        run=get_object_or_404(RotationRun,pk=args['run'],field=field,baseline=None)
        if run.state not in ('ready','partial') or archive_reason(run):
            return Response({'detail':'Refresh the baseline comparison first.'},status=409)
        args['run']=str(run.pk)
        args['date']=args['date'].isoformat()
        save=args.pop('save')
        for item in args['items']:
            for key,kind in [('cost_id','cost'),('quote_id','price')]:
                if key not in item:
                    continue
                source=get_object_or_404(FarmRecord,field=field,pk=item[key],type=kind)
                item[key]=str(source.pk)
                item[kind+'_source']=dict(date=source.date.isoformat(),amount=str(source.amount),unit=source.unit)
                if kind=='cost':
                    item['cost']=float(source.amount)/args['area']
                else:
                    item['price']=float(source.amount)
        data=calculate(run,args)
        if save:
            if any('reason' in r for r in data['results'].values()):
                return Response({'detail':'Missing climate evidence. Remove unsupported crops.'},status=400)
            saved=Estimate.objects.create(run=run,payload=data)
            return Response(dict(id=saved.pk,created=saved.created,**data),status=201)
        return Response(data)
