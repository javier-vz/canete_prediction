from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import unittest
import pandas as pd
from canete_rebuild.h4m_reference import compare_public_h4m_grid, PUBLIC_COLUMNS


class H4mReferenceTests(unittest.TestCase):
    def public(self,xy):
        n=len(xy)
        return pd.DataFrame({k:([x for x,y in xy] if k=='X' else [y for x,y in xy] if k=='Y' else [float(i+1) for i in range(n)]) for k in PUBLIC_COLUMNS})
    def test_partial_alignment_rejected_as_identical(self):
        h=self.public([(0,0),(250,0),(500,0)] + [(1000+i*250,0) for i in range(12823)])
        c=pd.DataFrame({'x':[0,250,750], 'y':[0,0,0], 'altitud_m':[1,2,4],
                        'pendiente_grados':[1,2,4], 'dist_rio_m_aprox':[1,2,4]})
        r=compare_public_h4m_grid(h,c)
        self.assertEqual(r['exact_coordinate_matches'],2)
        self.assertFalse(r['identical_spatial_mask'])
        self.assertFalse(r['model_comparison_permitted'])
    def test_public_match_only_environment(self):
        h=self.public([(0,0),(250,0)] + [(1000+i*250,0) for i in range(12824)])
        c=pd.DataFrame({'x':h.X, 'y':h.Y, 'altitud_m':h.altitud})
        r=compare_public_h4m_grid(h,c)
        self.assertTrue(r['identical_spatial_mask'])
        self.assertEqual(r['altitude_median_absolute_difference'],0)
    def test_restrict_labelled_inputs(self):
        h=self.public([(250*i,0) for i in range(12826)])
        h['presencia_sitio_nuevo']=0
        with self.assertRaisesRegex(ValueError,'restringidos'):
            compare_public_h4m_grid(h,pd.DataFrame({'x':[0.],'y':[0.]}))
    def test_duplicate_h4m_cells_rejected(self):
        h=self.public([(0,0)]*12826)
        with self.assertRaisesRegex(ValueError,'duplicadas'):
            compare_public_h4m_grid(h,pd.DataFrame({'x':[0.],'y':[0.]}))

if __name__=='__main__': unittest.main()
