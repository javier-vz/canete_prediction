"""Audit support comparability without deciding the archaeological study polygon."""
from pathlib import Path
import numpy as np
import pandas as pd
from .common import ROOT, derived, reportdir, dump_json
from .common_support import fine_within_coarse


def coverage_by_coarse(fine, coarse):
    if coarse.cell_id.duplicated().any() or fine.cell_id.duplicated().any():
        raise ValueError('Identificador de celda duplicado')
    inside, ix=fine_within_coarse(fine[['x','y']].to_numpy(float),
                                  coarse[['x','y']].to_numpy(float))
    linked=pd.DataFrame({'coarse_cell_id':coarse.cell_id.iloc[ix[inside]].to_numpy(),
                         'fine_cell_id':fine.cell_id.iloc[np.flatnonzero(inside)].to_numpy(),
                         'fine_point_record':fine.recorded_point_in_cell.iloc[np.flatnonzero(inside)].to_numpy()})
    counts=linked.groupby('coarse_cell_id',sort=False).agg(n_fine_cells=('fine_cell_id','size'),
                                         n_fine_recorded_cells=('fine_point_record','sum'))
    out=coarse[['cell_id','recorded_point_in_cell']].rename(columns={
        'cell_id':'coarse_cell_id','recorded_point_in_cell':'coarse_point_record'}).merge(
        counts,on='coarse_cell_id',how='left')
    out[['n_fine_cells','n_fine_recorded_cells']] = out[['n_fine_cells','n_fine_recorded_cells']].fillna(0).astype(int)
    if (out.n_fine_cells>25).any():
        raise ValueError('Un elemento de 250 m recibe más de 25 celdas finas: revisar mallas')
    out['mask_coverage']='FULL_25_CENTERS'
    out.loc[out.n_fine_cells<25,'mask_coverage']='PARTIAL_50M_MASK'
    out.loc[out.n_fine_cells==0,'mask_coverage']='NO_50M_MASK'
    out['fine_any_recorded_point'] = out.n_fine_recorded_cells>0
    out['conflict_between_50m_and_250m_incidence'] = out.fine_any_recorded_point != out.coarse_point_record.astype(bool)
    return out


def main(root=ROOT):
    root=Path(root);base=derived(root)
    coarse=pd.read_csv(base/'grilla_recalculada_250m_PRIVADA.csv.gz',usecols=[
        'cell_id','x','y','recorded_point_in_cell'])
    fine=pd.read_csv(base/'grilla_recalculada_50m_PRIVADA.csv.gz',usecols=[
        'cell_id','x','y','recorded_point_in_cell'])
    coverage=coverage_by_coarse(fine,coarse)
    coverage.to_csv(base/'02_auditoria_cobertura_250m_PRIVADA.csv',index=False)
    groups=coverage.mask_coverage.value_counts().to_dict()
    result={'status':'DIAGNOSTIC_NOT_APPROVED_DOMAIN',
      'coarse_cell_count':len(coarse),'fine_cell_count':len(fine),
      'fine_centers_inside_coarse_mask':int(coverage.n_fine_cells.sum()),
      'fine_common_nominal_km2':float(coverage.n_fine_cells.sum()*0.0025),
      'coarse_nominal_km2':float(len(coarse)*0.0625),
      'counts_by_coarse_coverage':{str(k):int(v) for k,v in groups.items()},
      'coarse_incidence_count':int(coverage.coarse_point_record.sum()),
      'coarse_incidence_from_fine_count':int(coverage.fine_any_recorded_point.sum()),
      'coarse_vs_fine_incidence_disagreements':int(coverage.conflict_between_50m_and_250m_incidence.sum()),
      'comparability_warning':'Same geographical support does not guarantee same archaeological sampling units or labels.',
      'unapproved_mask':True,
      'models_run':False}
    dump_json(reportdir(root)/'06_auditoria_dominio_CANDIDATO.json',result)
    print('Auditoría de cobertura:',result['counts_by_coarse_coverage'])
    return result
