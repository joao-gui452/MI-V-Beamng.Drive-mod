import sys; sys.path.insert(0, sys.argv[1]); S=sys.argv[1]
import numpy as np; from sample import sample
M=np.load(S+'/mesh.npz')
out={}
for m in ['mi5_body','mi5_glass','mi5_chassis']+[f'mi5_porta{s}_{i}' for s in 'de' for i in range(4)]:
    out[m]=sample(M[m+'__v'],M[m+'__t'],0.012).astype(np.float32); print(m,len(out[m]))
np.savez(S+'/pts.npz',**out)
