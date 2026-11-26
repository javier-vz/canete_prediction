"""Validate documentary review without deciding or filling missing archaeological facts."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from .common import ROOT, derived, reportdir, dump_json

ALLOWED_STATUS = {'PENDING_DOCUMENTARY_REVIEW','DOCUMENTED','UNRESOLVED_AFTER_REVIEW','EXCLUDED_AFTER_REVIEW'}
ALLOWED_SOURCE = {'UNASSIGNED','MINCUL','PAVC','DUAL','UNKNOWN'}


def validate_review(review, expected_ids):
    errors=[]
    if review.record_id.duplicated().any(): errors.append('ID duplicados en plantilla de revisión')
    if set(review.record_id.astype(str)) != set(expected_ids.astype(str)):
        errors.append('La plantilla no contiene los mismos 188 IDs de inventario previo')
    reviewed = 0
    n_pending=0
    for r in review.fillna('').to_dict('records'):
        rid=str(r['record_id'])
        st=str(r.get('institution_review_status',''))
        src=str(r.get('institution_proposed',''))
        if st not in ALLOWED_STATUS: errors.append(f'{rid}: estado de revisión desconocido {st}')
        if src not in ALLOWED_SOURCE: errors.append(f'{rid}: fuente propuesta desconocida {src}')
        if st == 'PENDING_DOCUMENTARY_REVIEW':
            n_pending += 1
            if src != 'UNASSIGNED': errors.append(f'{rid}: fuente declarada sin revisión documental')
            continue
        reviewed += 1
        if not str(r.get('reviewer','')).strip():
            errors.append(f'{rid}: faltan iniciales o nombre de revisor')
        if not str(r.get('review_date','')).strip():
            errors.append(f'{rid}: falta fecha de revisión')
        if st == 'DOCUMENTED':
            if src not in ('MINCUL','PAVC','DUAL'):
                errors.append(f'{rid}: DOCUMENTED necesita fuente MINCUL, PAVC o DUAL')
            if not str(r.get('evidence_document_reference','')).strip():
                errors.append(f'{rid}: falta referencia documental comprobable')
            if src in ('MINCUL','DUAL') and not str(r.get('official_document_id_confirmed','')).strip():
                errors.append(f'{rid}: falta identificador MINCUL verificado')
            if src in ('PAVC','DUAL') and not str(r.get('pavc_document_id_confirmed','')).strip():
                errors.append(f'{rid}: falta identificador PAVC verificado')
        if st in ('UNRESOLVED_AFTER_REVIEW','EXCLUDED_AFTER_REVIEW'):
            if src not in ('UNKNOWN','UNASSIGNED'):
                errors.append(f'{rid}: revisión no documentada no puede asignar MINCUL/PAVC')
            if not str(r.get('review_notes','')).strip():
                errors.append(f'{rid}: documentar la razón de la incertidumbre o exclusión')
    return {'records':len(review),'reviewed':reviewed,'pending':n_pending,
            'documented':int((review.institution_review_status=='DOCUMENTED').sum()),
            'errors':errors,'can_freeze_documentary_attribution':len(errors)==0 and n_pending==0}


def main(root=ROOT):
    root=Path(root);base=derived(root)
    inventory=pd.read_csv(base/'inventario_maestro_previo_PRIVADO.csv',usecols=['record_id'])
    review=pd.read_csv(base/'02_revision_fuentes_EDITABLE_PRIVADA.csv',keep_default_na=False)
    status=validate_review(review,inventory.record_id)
    dump_json(reportdir(root)/'07_validacion_revision_PENDIENTE.json',status)
    print('Revisión:',status['reviewed'],'de',status['records'],
          '| pendientes:',status['pending'],'| errores:',len(status['errors']))
    if status['errors']:
        for e in status['errors'][:15]: print(' -',e)
    if not status['can_freeze_documentary_attribution']:
        print('BLOQUEADO: no se congela procedencia ni se habilita entrenamiento.')
    else:
        print('VALIDACIÓN DOCUMENTAL COMPLETA. Falta aprobación científica del dominio y etiquetas.')
    return status
