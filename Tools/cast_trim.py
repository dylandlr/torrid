from cast_finish import *
# The left five loom strips are individual hair tints. The other three are burnished metal.
for n in sys.argv[1:] or json.loads((D/'Roles.json').read_text(encoding='utf-8-sig')):
    tint=[[18,15,16],[32,25,23],[43,34,28],[63,46,33],[123,117,106],[198,144,65],[139,79,35],[33,18,13]]
    u,v=np.indices((1024,1024))
    col=np.asarray(tint,dtype='f')[v//128]
    col*= (.68+.62*(u/1024)+.07*np.sin(u*.075+v*.017))[:,:,None]
    metal=np.where((v//128>=5)&(v//128<7),.75,.012).astype('f')
    pbr(n,'Wire',np.clip(col,0,255).astype('uint8'),metal,.49-.26*metal,.39)
