from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd, rasterio
from rasterio.features import rasterize
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]
EPOCHS={2015:[2015,2016],2020:[2019,2020,2021],2025:[2023,2024,2025]}
R={2015:np.mean([29195.746,14938.779]),2020:np.mean([10894.539,13138.504,18233.895]),2025:np.mean([8028.258,20201.552,24677.357])}
SEAS={'dry':[12,1,2],'pre':[3,4,5],'wet':[6,7,8,9],'post':[10,11]}; MIN={'dry':1,'pre':1,'wet':2,'post':1}
A=ROOT/'rusle/analysis'; C=ROOT/'rusle/c_factor'; RA=ROOT/'rusle/rusle_a'; OUT=A/'watermask_sensitivity'/'strict50pct'; OUT.mkdir(parents=True,exist_ok=True)
with rasterio.open(A/'common_terrestrial_mask.tif') as ref:
    domain=ref.read(1)==1; profile=ref.profile.copy(); shape=ref.shape; transform=ref.transform; crs=ref.crs
    def read(path):
        with rasterio.open(path) as s:
            assert (s.shape,s.transform,s.crs)==(shape,transform,crs),f'grid mismatch {path}'
            x=s.read(1).astype('float64'); nd=s.nodata
        if nd is not None: x[x==nd]=np.nan
        x[~np.isfinite(x)]=np.nan
        return x
    wf=read(C/'WFREQ_all_2014_2025.tif')
    k=read(RA/'K_factor_SI_30m.tif'); ls=read(RA/'LS_30m_master_v2.tif')
    zones_all=gpd.read_file(A/'zone94_LS_stats.gpkg').to_crs(crs)
    zones=zones_all[zones_all.area_ha_calc>=10].reset_index(drop=True)
    assert len(zones)==83
    zg=rasterize([(g,i+1) for i,g in enumerate(zones.geometry)],out_shape=shape,transform=transform,fill=0,dtype='int32')
    canal_path=C/'polder32_canals_utm32645.shp'
    canals=gpd.read_file(canal_path).to_crs(crs)
    geoms=[g.buffer(15) if g.geom_type in ('LineString','MultiLineString') else g for g in canals.geometry if g is not None and not g.is_empty]
    canal=rasterize(((g,1) for g in geoms),out_shape=shape,transform=transform,fill=0,all_touched=True,dtype='uint8').astype(bool)
    weights=pd.read_csv(C/'R_season_weights.csv').set_index('year').rename(columns={'pre_monsoon':'pre','monsoon':'wet','post_monsoon':'post'})
    out=[]; zoneout=[]; top_sets={}
    for epoch,years in EPOCHS.items():
        with rasterio.open(C/f'L8only_monthly_epoch_{epoch}.tif') as s:
            assert (s.shape,s.transform,s.crs)==(shape,transform,crs)
            arr=s.read().astype('float64'); desc=list(s.descriptions); nd=s.nodata
        if nd is not None: arr[arr==nd]=np.nan
        if not all(desc): raise ValueError(f'Missing band descriptions {epoch}')
        stack={d:arr[i] for i,d in enumerate(desc)}
        wt=weights.loc[years,['dry','pre','wet','post']].mean().to_dict()
        # Native C workflow excludes WFREQ >=0.8 and canal buffer; stricter comparison excludes >=0.5.
        masks={'baseline80':domain & ~canal & (np.nan_to_num(wf,nan=0)<0.8), 'strict50':domain & ~canal & (np.nan_to_num(wf,nan=0)<0.5)}
        def calc(mask):
            numerator=np.zeros(shape); denominator=np.zeros(shape)
            for season,months in SEAS.items():
                ndvis=[]
                for m in months:
                    v=stack[f'NDVI_m{m:02d}']; n=stack[f'N_m{m:02d}']
                    ndvis.append(np.where((n>=1)&np.isfinite(v)&mask,v,np.nan))
                cube=np.stack(ndvis); valid=np.isfinite(cube).sum(axis=0)
                ndvi=np.divide(np.nansum(cube,axis=0),valid,out=np.full(shape,np.nan),where=valid>0)
                ndvi=np.where(valid>=MIN[season],ndvi,np.nan); ok=np.isfinite(ndvi)
                clip=np.clip(np.where(ok,ndvi,0),0,.95); cv=np.exp(-2*clip/(1-clip))
                numerator+=np.where(ok,wt[season]*cv,0); denominator+=np.where(ok,wt[season],0)
            return np.divide(numerator,denominator,out=np.full(shape,np.nan),where=denominator>=.9)
        c80=calc(masks['baseline80']); c50=calc(masks['strict50'])
        # Compare both treatments on the identical strict-support cells to isolate C/mask effect.
        common80=masks['baseline80'] & np.isfinite(c80)&np.isfinite(k)&np.isfinite(ls)&(zg>0)
        common50=masks['strict50'] & np.isfinite(c50)&np.isfinite(k)&np.isfinite(ls)&(zg>0)
        rows=[]; vals={}
        for name,c in [('baseline80',c80),('strict50',c50)]:
            valid=(common80 if name=='baseline80' else common50) & np.isfinite(c)
            pixA=R[epoch]*k*ls*c
            means=[]; counts=[]
            for i,z in enumerate(zones.itertuples()):
                sel=valid&(zg==i+1); n=int(sel.sum()); counts.append(n); means.append(float(np.mean(pixA[sel])) if n>=10 else np.nan)
            vals[name]=np.array(means)
            for i,z in enumerate(zones.itertuples()): zoneout.append({'epoch':epoch,'zone_id':z.zone_id,'area_ha':z.area_ha_calc,'valid_cells':counts[i],'A_baseline80':vals['baseline80'][i] if name=='baseline80' else np.nan,'A_strict50':vals['strict50'][i] if name=='strict50' else np.nan})
            # save alternate C raster, tagged, with analysis-domain support
            prof2=profile.copy();prof2.update(dtype='float32',count=1,nodata=-9999,compress='lzw')
            with rasterio.open(OUT/f'C_epoch_{epoch}_VDK_WFREQ50.tif','w',**prof2) as dst:dst.write(np.where(np.isfinite(c),c,-9999).astype('float32'),1)
        for metric in ['baseline80','strict50']:
            x=vals[metric]; ids=np.isfinite(x); top=set(zones.loc[ids].iloc[np.argsort(x[ids])[-17:]].zone_id)
            top_sets[(epoch,metric)]=top
        rho=float(spearmanr(vals['baseline80'],vals['strict50'],nan_policy='omit').statistic)
        mean80=np.nanmean(vals['baseline80']); mean50=np.nanmean(vals['strict50'])
        out.append({'epoch':epoch,'baseline80_valid_cells':int(common80.sum()),'strict50_valid_cells':int(common50.sum()),'strict50_removed_vs_baseline_pct':100*(1-common50.sum()/common80.sum()),'zones_n10':int(np.isfinite(vals['strict50']).sum()),'mean_A_baseline80':mean80,'mean_A_strict50':mean50,'mean_A_change_pct':100*(mean50/mean80-1),'rank_spearman':rho,'top17_overlap':len(top_sets[(epoch,'baseline80')]&top_sets[(epoch,'strict50')]),'baseline80_only_top17':';'.join(sorted(top_sets[(epoch,'baseline80')]-top_sets[(epoch,'strict50')])),'strict50_only_top17':';'.join(sorted(top_sets[(epoch,'strict50')]-top_sets[(epoch,'baseline80')])),'water_cells_removed_extra':int((masks['baseline80']&~masks['strict50']).sum())})
    # consolidate zone rows
    zdf=pd.DataFrame(zoneout).groupby(['epoch','zone_id','area_ha'],as_index=False).agg({'valid_cells':'max','A_baseline80':'max','A_strict50':'max'})
    zdf.to_csv(OUT/'zone_A_strict50_common_support.csv',index=False)
    pd.DataFrame(out).to_csv(OUT/'strict50_summary.csv',index=False)
    scores=pd.read_csv(A/'zones_robust_core_8scenarios.csv')
    scorecols=['zone_id','area_ha_calc','core_hits_total_0_24']
    scores[scorecols].to_csv(OUT/'baseline_scenario_scores_for_comparison.csv',index=False)
    print(pd.DataFrame(out).to_string(index=False))



