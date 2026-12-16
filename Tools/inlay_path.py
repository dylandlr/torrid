"""Abrasion profile shared by the three studio lighting trials and final material."""
def abrade(inks,grains,names):
    for i,v in enumerate(inks):
        g=v.id_data
        def node(kind,x,y):
            n=g.nodes.new("ShaderNode"+kind)
            n.location=(x,y)
            return n
        wire=g.links.new
        pos=node('SeparateXYZ',-1178,1143)
        wire(next(n for n in g.nodes if n.type=='TEX_COORD').outputs['UV'],pos.inputs[0])
        last=pos.outputs[0]
        for j,(op,val) in enumerate([('SUBTRACT',.5),('ABSOLUTE',0.),('MULTIPLY',.47),('ADD',.714)]):
            scale=node('Math',-960+j*182,1143)
            scale.operation=op;scale.inputs[1].default_value=val
            wire(last,scale.inputs[0]);last=scale.outputs[0]
        wire(last,v.inputs[0])
        grains[i].inputs[0].default_value=.29 if names[i]['base']=='Damask' else .79
