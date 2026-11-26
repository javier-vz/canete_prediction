"""Optional read-only crosscheck with public H4m environmental data."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from canete_rebuild.h4m_reference import main

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--h4m-grid',default=None,help='Ruta CSV ambiental público de H4m')
    args=parser.parse_args()
    main(h4m_path=args.h4m_grid)
