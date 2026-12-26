"""python Tools/armoury/fx/pack.py CLOUD.npz NAME    Packs a solved cloud for the game (NAME.png) and the preview (NAME.bin).

The PNG is 16 by 96 tiles of 128x32: 48 moments of 32 slices, for a volume texture. Red: square root of fog/48 per metre. Green: light left. Blue: hot steam.
"""
import sys, numpy as np, cv2
v = np.load(sys.argv[1])['v'].astype('f'); assert v.shape == (48, 128, 32, 32, 3), v.shape
q = np.stack([np.sqrt(v[..., 0] / 48), v[..., 1], v[..., 2]], -1); print('over range', float((q > 1.0).mean())); q = (q.clip(0, 1) * 255 + .5).astype('u1')
q = q.transpose(0, 3, 2, 1, 4).reshape(1536, 32, 128, 3)                       # slice, Y, X
cv2.imwrite(sys.argv[2] + '.png', q.reshape(96, 16, 32, 128, 3).transpose(0, 2, 1, 3, 4).reshape(3072, 2048, 3)[..., ::-1])
np.concatenate([q, np.full(q.shape[:3] + (1,), 255, 'u1')], -1).tofile(sys.argv[2] + '.bin')
