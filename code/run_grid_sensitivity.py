from pathlib import Path
import numpy as np,pandas as pd,geopandas as gpd,rasterio
from rasterio.features import rasterize
from shapely.geometry import box
from math import ceil
P=Path(__file__).resolve().parents[1]; A=P/'rusle/analysis'; RDIR=P/'rusle/rusle_a'; C=P/'rusle/c_factor/out_C_monthly'; O=A/'grid_sensitivity'; O.mkdir(exist_ok=True)
ys=(2015,2020,2025); rv={2015:22067.2625,2020:14088.979333,2025:17635.722333}
with rasterio.open(A/'common_terrestrial_mask.tif') as s:
 mask=s.read(1)==1; shape=s.shape; tr=s.transform; crs=s.crs
 def rd(f):
  with rasterio.open(f) as q:
   assert(q.shape,q.transform,q.crs)==(shape,tr,crs),f
   x=q.read(1).astype(float); nd=q.nodata
  if nd is not None:x[x==nd]=np.nan
  x[~np.isfinite(x)]=np.nan
  return x
k=rd(RDIR/'K_factor_SI_30m.tif');ks=rd(RDIR/'K_factor_B_stewart_30m.tif');ls=rd(RDIR/'LS_30m_master_v2.tif');lg=rd(RDIR/'COP/LS_final_COP30.tif')
base=gpd.read_file(A/'zone94_LS_stats.gpkg').to_crs(crs); pol=base.geometry.union_all();base=base[base.area_ha_calc>=10]
bc=pd.read_csv(A/'zones_robust_core_8scenarios.csv');bu=base[base.zone_id.isin(set(bc.loc[bc.core_hits_total_0_24==24,'zone_id']))].geometry.union_all()
sc={}
for y in ys:
 cv=rd(C/f'C_epoch_{y}_vdk.tif');cd=rd(C/f'C_epoch_{y}_durigon.tif');cf=rd(C/f'C_epoch_{y}_fvc.tif')
 sc[y]={'FAB_EPIC_VDK':rv[y]*k*ls*cv,'FAB_STEWART_VDK':rv[y]*ks*ls*cv,'FAB_EPIC_DURIGON':rv[y]*k*ls*cd,'FAB_EPIC_FVC':rv[y]*k*ls*cf,'GLO_EPIC_VDK':rv[y]*k*lg*cv,'GLO_STEWART_VDK':rv[y]*ks*lg*cv,'GLO_EPIC_DURIGON':rv[y]*k*lg*cd,'GLO_EPIC_FVC':rv[y]*k*lg*cf}
bounds=pol.bounds; xmin,ymin,xmax,ymax=bounds; configs=[('500m',500,0,0),('1km',1000,0,0),('1km_shift500',1000,500,500),('2km',2000,0,0)]; sm=[]; all_scores=[]
for name,size,ox,oy in configs:
 x0=np.floor((xmin-ox)/size)*size+ox;y0=np.floor((ymin-oy)/size)*size+oy;x1=np.ceil((xmax-ox)/size)*size+ox;y1=np.ceil((ymax-oy)/size)*size+oy; geoms=[];ids=[]
 for x in np.arange(x0,x1,size):
  for y in np.arange(y0,y1,size):
   g=box(x,y,x+size,y+size).intersection(pol)
   if g.area>=100000: geoms.append(g);ids.append(f'{name}_{len(ids)+1:04d}')
 z=gpd.GeoDataFrame({'zone_id':ids,'area_ha':[g.area/1e4 for g in geoms]},geometry=geoms,crs=crs);zg=rasterize([(g,i+1) for i,g in enumerate(geoms)],out_shape=shape,transform=tr,fill=0,dtype='int32');score=np.zeros(len(z),int)
 for yr in ys:
  for sn,a in sc[yr].items():
   means=[]
   for i in range(1,len(z)+1):
    m=mask&(zg==i)&np.isfinite(a);means.append(np.mean(a[m]) if m.sum()>=10 else np.nan)
   m=np.array(means); nt=ceil(.2*np.isfinite(m).sum()); ix=np.argsort(np.nan_to_num(m,nan=-np.inf))[-nt:];score[ix]+=1
 for i,row in enumerate(z.itertuples()):all_scores.append({'grid':name,'zone_id':row.zone_id,'area_ha':row.area_ha,'score_0_24':score[i]})
 sel=z.iloc[np.where(score==24)[0]].geometry.union_all() if (score==24).any() else None
 inter=sel.intersection(bu).area if sel is not None else 0;union=sel.union(bu).area if sel is not None else bu.area
 sm.append({'grid':name,'cell_size_m':size,'offset_x_m':ox,'offset_y_m':oy,'retained_units':len(z),'top_quintile_each_scenario':nt,'strict24_count':int((score==24).sum()),'strict_union_IoU_vs_original1km':inter/union if union else np.nan,'baseline_strict_area_recovered':inter/bu.area if bu.area else np.nan,'strict24_ids':';'.join(z.iloc[np.where(score==24)[0]].zone_id)})
 z.to_file(O/f'grid_{name}.gpkg',driver='GPKG')
pd.DataFrame(sm).to_csv(O/'grid_sensitivity_summary.csv',index=False);pd.DataFrame(all_scores).to_csv(O/'grid_zone_scores.csv',index=False);print(pd.DataFrame(sm).to_string(index=False))
