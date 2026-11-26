from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import unittest
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, box
from canete_rebuild.reconciliation import parse_mincul_description, official_catalog, match_candidates
from canete_rebuild.support_audit import coverage_by_coarse
from canete_rebuild.review_gate import validate_review

class ReconciliationTests(unittest.TestCase):
    def test_nested_html_ministry_fields(self):
        s='<table><tr><td><table><tr><td>FID</td><td>12</td></tr><tr><td>nomb_map</td><td>Cerro A</td></tr></table></td></tr></table>'
        self.assertEqual(parse_mincul_description(s),{'FID':'12','nomb_map':'Cerro A'})
        s='<table><tr><td>nombre_map</td><td>Área B</td></tr><tr><td>resolucion</td><td>RD-2</td></tr></table>'
        self.assertEqual(parse_mincul_description(s)['nombre_map'],'Área B')
    def test_distance_is_candidate_not_attribution(self):
        sites=gpd.GeoDataFrame({'record_id':['PRE-0001','PRE-0002']},geometry=[Point(5,5),Point(500,500)],crs=32718)
        off=gpd.GeoDataFrame({'id':['ID_A'],'description':['<td>nomb_map</td><td>Test</td>']},
                             geometry=[box(0,0,10,10)],crs=32718)
        catalog=official_catalog(off,'delimitados','sha')
        result=match_candidates(sites,off,catalog,'delimitados',threshold_m=100)
        self.assertEqual(int((result.spatial_relation=='WITHIN_THRESHOLD').sum()),1)
        self.assertTrue(result.candidate_not_verified.all())
        self.assertEqual(result.loc[result.record_id=='PRE-0001','nomb_map'].iloc[0],'Test')
    def test_coverage_aggregation_not_source_identity(self):
        coarse=pd.DataFrame({'cell_id':['250A'],'x':[125.],'y':[125.],'recorded_point_in_cell':[1]})
        fine=pd.DataFrame({'cell_id':[f'50_{i}' for i in range(25)],
                           'x':np.tile([25.,75.,125.,175.,225.],5),
                           'y':np.repeat([25.,75.,125.,175.,225.],5),
                           'recorded_point_in_cell':[0]*25})
        a=coverage_by_coarse(fine,coarse)
        self.assertEqual(a.loc[0,'n_fine_cells'],25)
        self.assertTrue(a.loc[0,'conflict_between_50m_and_250m_incidence'])
    def test_unverified_sources_cannot_freeze(self):
        frame=pd.DataFrame([{'record_id':'PRE-0001','institution_review_status':'PENDING_DOCUMENTARY_REVIEW',
                            'institution_proposed':'UNASSIGNED'}])
        r=validate_review(frame,pd.Series(['PRE-0001']))
        self.assertFalse(r['can_freeze_documentary_attribution'])
        frame.loc[0,'institution_review_status']='DOCUMENTED'
        frame.loc[0,'institution_proposed']='PAVC'
        r=validate_review(frame,pd.Series(['PRE-0001']))
        self.assertFalse(r['can_freeze_documentary_attribution'])
        self.assertTrue(any('falta identificador PAVC' in e for e in r['errors']))

if __name__=='__main__': unittest.main()
