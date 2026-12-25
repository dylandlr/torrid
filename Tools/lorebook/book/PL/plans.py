# (entry,'layout') = a spread; [(entries..,'layout'),(entries..,'layout')] = two single pages; O = opening
PLAN={
1:[('O',0,'W'),[(0,'H'),(14,'T')],(1,'FL'),(2,'FR'),[(3,'C'),(4,'C')],(5,'W2'),[(6,'H'),(13,'T')],(7,'W1'),(8,'FR'),(9,'FL'),[(10,12,'N'),(11,'T')],(15,'W4'),(16,'D'),(17,'FR'),(18,'TT'),(19,'W3')],
2:[('O','c0_wayin','P'),(0,'FL'),[(1,'C'),(10,'C')],(2,'FR'),(3,'FL'),(4,'FR'),[(5,'C'),(9,'C')],(6,'FL'),(7,'FR'),(8,'FL'),[(11,'C'),(12,'C')],(13,'FR'),[(14,'C'),(15,'C')],(16,'FL'),(17,'FR'),(18,'TT')],
3:[('O',18,'W'),(0,'W2'),(1,'FL'),[(2,'H'),(5,'C')],(3,'FR'),(4,'FL'),[(6,'C'),(7,'H')],[(8,'H'),(9,'H')],(10,'W1'),(11,'FL'),(12,'FR'),(13,'W4'),(14,'D'),(15,'W3'),(16,'W2'),(17,'W1'),[(18,'N'),(19,'T')]],
4:[('O','c2_tramnight','W'),(0,'W2'),(2,'FL'),(3,'FR'),(4,'FL'),(5,'FR'),[(1,'H'),(13,'T')],(6,'W3'),(7,'FL'),(8,'FR'),(9,'FL'),(10,'FR'),[(11,'C'),(15,'C')],(12,'FL'),[(14,'C'),(16,'H')],(17,'FR'),(18,'FL'),(19,'TT')],
5:[('O',0,'P'),[(0,'N'),(2,'H')],(1,'D'),(3,'W2'),(4,'W3'),(5,'FL'),[(6,'H'),(18,'C')],(7,'D'),(8,'FR'),(9,'FL'),(10,'W1'),(11,'FR'),(12,'FL'),(13,'D'),(15,'FR'),(16,'FL'),(17,'W4'),[(14,'H'),(19,'T')],(20,'FR')],
6:[('O',15,'W'),[(0,'C'),(16,'C')],(1,'W2'),(2,'FL'),(3,'FR'),(4,'FL'),(5,'W1'),[(6,'C'),(9,'C')],(7,'FR'),(8,'FL'),(10,'FR'),(11,'FL'),(12,'FR'),(13,'W4'),(14,'FL'),[(15,'N'),(17,'C')]],
7:[('O','c4_handcart','P'),[(0,'H'),(15,'T')],(1,'W2'),(2,'FL'),(3,'D'),(5,'W1'),(9,'W4'),[(4,'C'),(10,'H')],(6,'FL'),(7,'D'),(8,'FR'),(11,'FL'),(12,'W3'),(13,'W2'),(14,'FR'),(16,'D')],
8:[('O',0,'W'),[(0,'N'),(2,'C')],(1,'FL'),[(3,'C'),(6,'C')],(4,'FR'),(5,'FL'),(7,'FR'),[(8,9,'N'),(10,'N')],[(11,'C'),(12,'C')],(13,'TT'),[(14,'H'),(16,'C')],(15,'W3'),(17,'W2'),(18,'W1')],
}
POS={}
NUMS={}
# pictures for entries that have none, from the book's own stock: (chapter, entry) -> (picture, caption)
XP={(1,0):('c4_cordage','Net Wharf. The beds hang from the ceilings, out of the tide.'),
(1,14):('c2_sluice','The day the river was shut. The officials lift their hems from water that isn’t there.'),
(1,18):('c2_evidence','A clipped coupon, a Dryhand’s key, a fish tag, a wooden spoon turned blue, an empty jar.'),
(5,2):('c7_seed','A pear seed, with bloom on its coat and one fingerprint in the bloom.'),
(5,14):('c0_rainday','Umbrella day.'),
(5,20):('c0_cover_eclipse','Noon.'),
(7,0):('c4_tallow','Tallow Steps, the evening after the front doors went.')}
