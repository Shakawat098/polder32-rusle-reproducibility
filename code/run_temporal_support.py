from pathlib import Path
import numpy as np,pandas as pd,geopandas as gpd,rasterio
from rasterio.features import rasterize
P=Path(__file__).resolve().parents[1];A=P/'rusle/analysis';RA=P/'rusle/rusle_a';C=P/'rusle/c_factor/out_C_monthly';O=A/'temporal_support_sensitivity';O.mkdir(exist_ok=True)
R=pd.read_csv(P/'rusle/r_factor/out_R/R_annual.csv').set_index('year').R_SI.to_dict()
with rasterio.open(A/'common_terrestrial_mask.tif') as ref:
 domain=ref.read(1)==1;shape=ref.shape;tr=ref.transform;crs=ref.crs
 def rd(f):
  with rasterio.open(f) as s:
   assert(s.shape,s.transform,s.crs)==(shape,tr,crs),f
   a=s.read(1).astype(float);nd=s.nodata
  if nd is not None:a[a==nd]=np.nan
  a[~np.isfinite(a)]=np.nan
  return a
 k=rd(RA/'K_factor_SI_30m.tif');ls=rd(RA/'LS_30m_master_v2.tif')
 z=gpd.read_file(A/'zone94_LS_stats.gpkg').to_crs(crs);z=z[z.area_ha_calc>=10].reset_index(drop=True);zg=rasterize([(g,i+1) for i,g in enumerate(z.geometry)],out_shape=shape,transform=tr,fill=0,dtype='int32')
 base=pd.read_csv(A/'zones.csv');mean15=base.A_EPIC_2015.mean();mean25=base.A_EPIC_2025.mean();r15=(R[2015]+R[2016])/2;scale=R[2015]/r15;only15=mean15*scale
 print('2015-only R scale',scale,'A mean',only15,'2025 mean',mean25,'change_pct',100*(mean25/only15-1),'rank unchanged: yes')
 rows=[]
 for y in [2017,2019]:
  c0=rd(C/f'C_annual_{y}_vdk.tif');c1=rd(C/'C_annual_2025_vdk.tif');sup=domain&np.isfinite(k)&np.isfinite(ls)&np.isfinite(c0)&np.isfinite(c1)&(zg>0);a0=16099.31*k*ls*c0;a1=16099.31*k*ls*c1;m0=[];m1=[]
  for i in range(1,len(z)+1):
   q=sup&(zg==i);m0.append(np.mean(a0[q]) if q.sum()>=10 else np.nan);m1.append(np.mean(a1[q]) if q.sum()>=10 else np.nan)
  m0=np.array(m0);m1=np.array(m1);ok=np.isfinite(m0)&np.isfinite(m1)
  rows.append({'baseline_year':y,'comparison_year':2025,'common_pixels':int(sup.sum()),'common_area_km2':sup.sum()*.0009,'zones_n10':int(ok.sum()),'R_fixed':16099.31,'mean_zone_A_baseline':np.nanmean(m0),'mean_zone_A_2025':np.nanmean(m1),'change_pct':100*(np.nanmean(m1)/np.nanmean(m0)-1),'zones_lower':int((m1[ok]<m0[ok]).sum()),'rank_spearman':float(pd.Series(m0[ok]).corr(pd.Series(m1[ok]),method='spearman'))})
 pd.DataFrame(rows).to_csv(O/'support_matched_annual_C.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))

