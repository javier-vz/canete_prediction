"""Etapa 2: source-preserving, non-automatic MINCUL–PAVC archaeological reconciliation.

No KML overlap, distance, Excel row, or site name establishes institutional provenance.
All record-level outputs remain within data/private/derived/.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import json

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely.geometry import Point

from .common import ROOT, config, source, derived, reportdir, dump_json, sha256
from .inventory import load_kmz


class _Cells(HTMLParser):
    """Capture nested table cells separately (KMZ wraps the attribute table in a td)."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.cells = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'td':
            self.stack.append([])

    def handle_endtag(self, tag):
        if tag.lower() == 'td' and self.stack:
            content = self.stack.pop()
            self.cells.append(' '.join(''.join(content).split()))

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].append(data)


OFFICIAL_FIELDS = ('FID', 'nomb_map', 'nombre_map', 'clas_map', 'estado_l', 'estado_r', 'tipo_resol', 'resol', 'resolucion', 'fecha_reso', 'distrito', 'provincia', 'departamen')


def parse_mincul_description(html):
    """Read keys in the KMZ's HTML table; preserve source strings as written."""
    p = _Cells()
    p.feed(str(html or ''))
    cells = p.cells
    return {key: cells[i+1] for i, cell in enumerate(cells[:-1]) if (key := cell.strip()) in OFFICIAL_FIELDS}


def official_catalog(g, layer, hash_value):
    table = g.reset_index(drop=True)
    info = [parse_mincul_description(s) for s in table['description'].fillna('')]
    rows = []
    for i, (record, row) in enumerate(zip(info, table.itertuples(index=False))):
        rows.append({'mincul_ref': f'{layer}:{getattr(row, "id", "row"+str(i))}',
                     'layer': layer, 'kmz_sha256': hash_value,
                     'kmz_id': getattr(row, 'id', None),
                     'fid': record.get('FID', ''),
                     'nomb_map': record.get('nomb_map', record.get('nombre_map', '')),
                     'clas_map': record.get('clas_map', ''),
                     'estado_l': record.get('estado_l', ''),
                     'estado_r': record.get('estado_r', ''),
                     'resol': record.get('resol', record.get('resolucion', '')),
                     'distrito': record.get('distrito', ''),
                     'provincia': record.get('provincia', ''),
                     'departamen': record.get('departamen', ''),
                     'fecha_reso': record.get('fecha_reso', '')})
    return pd.DataFrame(rows)


def match_candidates(points, official, catalog, layer, threshold_m=100):
    """All official geometries within threshold plus closest feature as context.

    A nearest feature outside threshold is NOT a source attribution.
    """
    if points.crs != official.crs:
        raise ValueError('CRS incompatibles: puntos y capa oficial')
    if len(points) == 0 or len(official) == 0:
        return pd.DataFrame()
    # Spatial index queries avoid NxM pairwise distance computations.
    buffered = points.copy()
    buffered['geometry'] = buffered.geometry.buffer(threshold_m)
    near = gpd.sjoin(buffered[['record_id', 'geometry']],
                     official[['geometry']], how='inner', predicate='intersects')
    candidates = {}
    for q, a in near.iterrows():
        idx = int(a['index_right'])
        actual_dist = float(points.geometry.loc[q].distance(official.geometry.iloc[idx]))
        if actual_dist <= threshold_m + 1e-8:
            candidates[(q, idx)] = ('WITHIN_THRESHOLD', actual_dist)
    nearest = gpd.sjoin_nearest(points[['record_id', 'geometry']],
                               official[['geometry']], how='left', distance_col='distance_m')
    for q, a in nearest.iterrows():
        idx = a.get('index_right')
        if pd.notna(idx):
            key = (q, int(idx))
            candidates.setdefault(key, ('NEAREST_CONTEXT_ONLY', float(a.distance_m)))
    records = []
    for (query_index, idx), (kind, distance) in sorted(candidates.items()):
        meta = catalog.iloc[idx]
        d = {'record_id': str(points.at[query_index, 'record_id']),
             'layer': layer, 'spatial_relation': kind,
             'distance_m': round(distance, 3),
             'intersects_geometry': bool(distance < 0.001),
             'candidate_not_verified': True}
        d.update(meta.to_dict())
        records.append(d)
    return pd.DataFrame(records)


def match_excel(master, excel_path, tolerance_m=2.0):
    """Link 2 sheets as possible field-record concordances, never identity proof.

    Cuadros zonas contains perimeter vertices and is intentionally excluded.
    """
    filename = Path(excel_path)
    if not filename.exists():
        return pd.DataFrame(), {'file_available': False}
    rows = []
    sheets = {'Puntos Ale': ('x', 'y'), 'Puntos Dina': ('X', 'Y')}
    for sh, (xcol, ycol) in sheets.items():
        d = pd.read_excel(filename, sheet_name=sh)
        if not {xcol, ycol}.issubset(d):
            raise ValueError(f'Columnas no encontradas en {sh}')
        for i, v in d.iterrows():
            x = pd.to_numeric(v[xcol], errors='coerce')
            y = pd.to_numeric(v[ycol], errors='coerce')
            if not np.isfinite(x) or not np.isfinite(y):
                continue
            rows.append({'sheet': sh, 'sheet_row': i+2, 'point_name_as_written':
                        str(v.get('Sitio arqueológico', '')).strip() if sh=='Puntos Ale' else '',
                        'point_id_as_written': str(v.get('ID', '')).strip() if sh=='Puntos Dina' else '',
                        'x': x, 'y': y})
    e = pd.DataFrame(rows)
    if e.empty:
        return pd.DataFrame(), {'file_available': True, 'usable_excel_coordinates': 0}
    tree = cKDTree(e[['x', 'y']].to_numpy(float))
    match = tree.query_ball_point(master[['x','y']].to_numpy(float), r=tolerance_m)
    links = []
    for i, nearby in enumerate(match):
        for idx in nearby:
            a=e.iloc[idx]; b=master.iloc[i]
            links.append({'record_id': b.record_id, 'sheet': a.sheet,
                          'sheet_row': int(a.sheet_row),
                          'point_name_as_written': a.point_name_as_written,
                          'point_id_as_written': a.point_id_as_written,
                          'distance_m': round(float(np.hypot(b.x-a.x,b.y-a.y)),3),
                          'documentary_role': 'UNKNOWN_NOT_ASSIGNED',
                          'source_assignment_allowed': False})
    result = pd.DataFrame(links,columns=['record_id','sheet','sheet_row','point_name_as_written',
                          'point_id_as_written','distance_m','documentary_role','source_assignment_allowed'])
    return result, {'file_available': True, 'usable_excel_coordinates': len(e),
                    'matched_unique_master_records': int(result.record_id.nunique()),
                    'links_by_sheet': {key: int((result.sheet==key).sum()) for key in sheets}}


def candidate_summary(master, candidates, excel_links):
    out = master[['record_id', 'original_row', 'chronology', 'source_group',
                  'coordinate_consistent', 'duplicate_xy']].copy()
    hit = candidates[candidates.spatial_relation=='WITHIN_THRESHOLD'].copy()
    grouped = hit.groupby('record_id')
    nearest = candidates.sort_values(['record_id','distance_m','layer']).drop_duplicates('record_id')
    out['official_candidates_100m'] = out.record_id.map(grouped.size()).fillna(0).astype(int)
    out['mincul_nearest_name_unverified'] = out.record_id.map(nearest.set_index('record_id')['nomb_map']).fillna('')
    out['mincul_nearest_distance_m'] = out.record_id.map(nearest.set_index('record_id')['distance_m'])
    out['mincul_nearest_ref'] = out.record_id.map(nearest.set_index('record_id')['mincul_ref']).fillna('')
    if excel_links.empty:
        out['excel_links_2m'] = 0
        out['excel_sheets'] = ''
    else:
        out['excel_links_2m'] = out.record_id.map(excel_links.groupby('record_id').size()).fillna(0).astype(int)
        out['excel_sheets'] = out.record_id.map(excel_links.groupby('record_id').sheet.apply(
            lambda x: ';'.join(sorted(set(x))))).fillna('')
    out['institution_review_status'] = 'PENDING_DOCUMENTARY_REVIEW'
    out['institution_proposed'] = 'UNASSIGNED'
    out['official_document_id_confirmed'] = ''
    out['pavc_document_id_confirmed'] = ''
    out['evidence_document_reference'] = ''
    out['same_archaeological_site_as'] = ''
    out['record_type_confirmed'] = ''
    out['reviewer'] = ''
    out['review_date'] = ''
    out['review_notes'] = ''
    return out


def main(root=ROOT):
    root=Path(root); cfg=config(root/'configs/project.yml')
    base=derived(root)
    master_file=base/'inventario_maestro_previo_PRIVADO.csv'
    if not master_file.exists(): raise FileNotFoundError('Ejecutar Etapa 1: 01_reconstruir_inventario.py')
    master=pd.read_csv(master_file)
    if master.record_id.duplicated().any() or master.shape[0]!=cfg['project']['original_points']:
        raise ValueError('Inventario previo inconsistente: revisar Etapa 1')
    pts = gpd.GeoDataFrame(master[['record_id']].copy(),
                            geometry=gpd.points_from_xy(master.x, master.y),crs='EPSG:32718')
    candidates=[]
    layer_counts={}
    for key, layer in [('mincul_delimitados','delimitados'),('mincul_declarados','declarados')]:
        path=source(key,cfg,root)
        g=load_kmz(path).reset_index(drop=True)
        meta=official_catalog(g,layer,sha256(path))
        results=match_candidates(pts,g,meta,layer,cfg['matching']['proximity_m'])
        candidates.append(results)
        layer_counts[layer]=len(g)
    candidate_df=pd.concat(candidates,ignore_index=True)
    candidate_df.to_csv(base/'02_mincul_candidatos_PRIVADO.csv',index=False)
    excel_path=root/'data/private/archive/campo/Prospeccion puntos.xlsx'
    excel_links, excel_stats=match_excel(master,excel_path,
                                         cfg.get('reconciliation',{}).get('excel_tolerance_m',2))
    excel_links.to_csv(base/'02_correspondencias_excel_PRIVADO.csv',index=False)
    summary=candidate_summary(master,candidate_df,excel_links)
    # This is an initial review form, never overwrite the team's manual decisions.
    review_file=base/'02_revision_fuentes_EDITABLE_PRIVADA.csv'
    created_review=False
    if not review_file.exists():
        summary.to_csv(review_file,index=False)
        created_review=True
    hit=candidate_df[candidate_df.spatial_relation=='WITHIN_THRESHOLD']
    stat={'status':'REVIEW_REQUIRED_NOT_SOURCE_ATTRIBUTION',
          'n_prior_records':len(master),
          'n_unique_records_with_official_candidate_100m':int(hit.record_id.nunique()),
          'n_candidate_rows_100m':len(hit),
          'n_records_without_100m_candidate':int(len(master)-hit.record_id.nunique()),
          'candidate_counts_by_layer':{k:int((hit.layer==k).sum()) for k in layer_counts},
          'official_features_by_layer':layer_counts,
          'excel':excel_stats,
          'editable_form_created':created_review,
          'form_preserved_if_existing':True,
          'institution_assigned_automatically':0,
          'site_entities_deduplicated_automatically':0,
          'source_hash_sha256':sha256(source('sites',cfg,root)),
          'notes':['La proximidad espacial no demuestra procedencia institucional.',
                   'Una coincidencia de Excel no demuestra fecha ni tipo de evidencia.',
                   'No se modifica el inventario original ni las etiquetas de Etapa 1.',
                   'Los vértices de Cuadros zonas NO son sitios independientes.']}
    dump_json(reportdir(root)/'05_conciliacion_documental_PENDIENTE.json',stat)
    print('Etapa 2 documental:',json.dumps({k:stat[k] for k in ['n_prior_records',
          'n_unique_records_with_official_candidate_100m','n_candidate_rows_100m',
          'n_records_without_100m_candidate']},ensure_ascii=False))
    return stat
