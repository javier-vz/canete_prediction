"""Read-only comparison with the PUBLIC H4m environmental 250-m grid.

Never imports archaeological reference labels or site-distance columns. H4m is a
separate frozen experiment; its calibration and labels must not enter RF training.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
from .common import ROOT, derived, reportdir, dump_json, required_columns

PUBLIC_COLUMNS = ('X', 'Y', 'altitud', 'pendiente', 'dist_river_m',
                  'dist_river_norm', 'p_norm', 'h_norm', 'W_river', 'W_corridor')
RESTRICTED_COLUMNS = frozenset(('distancia_sitios_nuevos',
                                'presencia_sitio_nuevo', 'distancia_mincul'))
PINNED_H4M_SHA = 'a4759fe409f176c2a5ee28e1a1a874c09de3c448'
H4M_GRID_NAME = 'grilla_con_W_hidrica_publica.csv'


def _unique_coordinates(frame, cols, name):
    required_columns(frame, cols, name)
    if frame[list(cols)].isna().any().any():
        raise ValueError(f'{name}: coordenadas ausentes')
    if frame.duplicated(list(cols)).any():
        raise ValueError(f'{name}: celdas duplicadas')


def compare_public_h4m_grid(h4m: pd.DataFrame, coarse: pd.DataFrame) -> dict:
    """Only aggregate environmental comparisons, never labels or site coordinates.

    Not a proof of identical archaeology: even exact geometric alignment leaves
    archaeological observation types and label-making rules unresolved.
    """
    dangerous=RESTRICTED_COLUMNS.intersection(h4m.columns)
    if dangerous:
        raise ValueError(f'El archivo H4m contiene campos arqueológicos restringidos: {sorted(dangerous)}. '
                         'Utiliza exclusivamente grilla_con_W_hidrica_publica.csv')
    required_columns(h4m, PUBLIC_COLUMNS, 'grilla H4m pública')
    required_columns(coarse, ['x', 'y'], 'grilla de 250 m reconstruida')
    _unique_coordinates(h4m, ('X','Y'), 'grilla H4m')
    _unique_coordinates(coarse, ('x','y'), 'grilla 250 m')
    if len(h4m)!=12826:
        raise ValueError(f'H4m público: se esperaban 12826 celdas, hay {len(h4m)}')
    if not np.isfinite(h4m[['X','Y']].to_numpy(dtype=float)).all():
        raise ValueError('H4m contiene coordenadas no finitas')
    if not np.isfinite(coarse[['x','y']].to_numpy(dtype=float)).all():
        raise ValueError('Grilla local contiene coordenadas no finitas')
    common = h4m[list(PUBLIC_COLUMNS)].merge(
        coarse[['x','y'] + [k for k in ('altitud_m','pendiente_grados','dist_rio_m_aprox') if k in coarse.columns]],
        left_on=['X','Y'], right_on=['x','y'], how='inner', validate='one_to_one')
    result={
        'reference_repository':'https://github.com/javier-vz/canete-corridor-model-h4m',
        'reference_commit':PINNED_H4M_SHA,
        'reference_kind':'PUBLIC_ENVIRONMENTAL_GRID_NO_ARCHAEOLOGICAL_LABELS',
        'reference_cells':int(len(h4m)),
        'local_coarse_cells':int(len(coarse)),
        'exact_coordinate_matches':int(len(common)),
        'reference_cells_without_local_match':int(len(h4m)-len(common)),
        'local_cells_without_reference_match':int(len(coarse)-len(common)),
        'identical_spatial_mask':bool(len(common)==len(h4m)==len(coarse)),
        'model_comparison_permitted':False,
        'warning':'Matching coordinates do not establish matching archaeological inventories, labels, hydrographic inputs, nor absence data.'
    }
    for local,reference,tag in [('altitud_m','altitud','altitude'),
                                 ('pendiente_grados','pendiente','slope'),
                                 ('dist_rio_m_aprox','dist_river_m','river_distance')]:
        if local in common:
            a=common[local].to_numpy(dtype=float)
            b=common[reference].to_numpy(dtype=float)
            valid=np.isfinite(a)&np.isfinite(b)
            result[tag+'_paired_valid_cells']=int(valid.sum())
            result[tag+'_median_absolute_difference']=float(np.median(np.abs(a[valid]-b[valid]))) if valid.any() else None
            result[tag+'_maximum_absolute_difference']=float(np.max(np.abs(a[valid]-b[valid]))) if valid.any() else None
    return result


def main(root=ROOT, h4m_path=None):
    root=Path(root)
    path=(Path(h4m_path).expanduser() if h4m_path else root/'data/private/reference/h4m'/H4M_GRID_NAME)
    if not path.exists():
        raise FileNotFoundError(
            f'Falta el insumo AMBIENTAL público H4m: {path}. '
            'Descárgalo desde la ruta data/grilla_con_W_hidrica_publica.csv del commit fijado '
            f'{PINNED_H4M_SHA} y cópialo aquí; no uses el CSV arqueológico restringido.')
    # Read only the public ten columns. Refuse files with forbidden columns in header.
    hdr=pd.read_csv(path,nrows=0)
    illegal=RESTRICTED_COLUMNS.intersection(hdr.columns)
    if illegal:
        raise ValueError(f'Este archivo no es el CSV ambiental público: {sorted(illegal)}')
    h4m=pd.read_csv(path,usecols=list(PUBLIC_COLUMNS))
    local=pd.read_csv(derived(root)/'grilla_recalculada_250m_PRIVADA.csv.gz',
                      usecols=['x','y','altitud_m','pendiente_grados','dist_rio_m_aprox'])
    result=compare_public_h4m_grid(h4m,local)
    out=reportdir(root)/'08_h4m_mascara_y_ambiente_REFERENCIA.json'
    dump_json(out,result)
    print('H4m: celdas coincidentes',result['exact_coordinate_matches'],
          '| máscaras idénticas:',result['identical_spatial_mask'])
    print('Comparación de modelos habilitada: NO; requiere protocolo y etiquetas comunes.')
    return result
