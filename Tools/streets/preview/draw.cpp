int main(int c,char**v){
 {std::string s=v[3];size_t p=0;while(p<s.size()){size_t q=s.find(',',p);if(q==std::string::npos)q=s.size();FCommandLine::On().insert(s.substr(p,q-p));p=q+1;}}
 std::set<std::pair<int,int>>near;for(int k=4;k<c;k++){int i,j;sscanf(v[k],"%d,%d",&i,&j);near.insert({i,j});}
 int ring=atoi(v[2]);FILE*f=fopen(v[1],"wb");long total=0;
 for(int I=-ring-1;I<=ring+1;I++)for(int J=-ring-1;J<=ring+3;J++){
  FBrick b;b.Site=Survey(I,J);b.LOD=near.count({I,J})?2:std::abs(I)<=ring&&J>=-ring&&J<=ring+1?1:0;FPen p(b);BuildBlock(p,I,J);
  if(FCommandLine::On().count("Lots")){for(auto&L:b.Lots)printf("lot %d %d %.4f %.4f %.4f %.4f %.4f %.4f %d %d %d %d %d %d %d\n",I,J,L.Front.X,L.Front.Y,L.X.X,L.X.Y,L.Width,L.Depth,L.Floors,L.Kind,L.Seed,L.Number,L.Directory,L.Arcade,L.Lane);
   for(auto&q:b.Solid)printf("solid %d %d %.4f %.4f %.4f %.4f\n",I,J,q.Mid.X,q.Mid.Y,q.Half.X,q.Half.Y);
   auto R=Streets(I,J,b.Site);printf("kerb %d %d",I,J);for(auto&q:Footprint(R,true))printf(" %.4f %.4f",q.X+b.Site.X,q.Y+b.Site.Y);puts("");}
if(b.LOD==2)Goods(p);long tris=0;
  for(int s=0;s<=FPen::Oriel;s++){auto&B=p.B[s];if(!B.Points.Num())continue;int h[4]={s,B.Points.Num(),B.Indices.Num(),b.LOD};fwrite(h,4,4,f);tris+=B.Indices.Num()/3;
   for(int k=0;k<B.Points.Num();k++){Z q=B.Points[k]*.01;float r[7]={(float)(q.X+b.Site.X),(float)(q.Y+b.Site.Y),(float)q.Z,(float)B.UV[k].X,(float)B.UV[k].Y,(float)B.Light[k].X,(float)B.Light[k].Y};fwrite(r,4,7,f);FColor o=B.Colors[k];uint8 l[4]={o.R,o.G,o.B,255};fwrite(l,1,4,f);}
   fwrite(&B.Indices.a[0],4,B.Indices.Num(),f);}
  for(auto&q:b.Lanterns)printf("lamp %.2f %.2f %.2f\n",q.X+b.Site.X,q.Y+b.Site.Y,q.Z);total+=tris;if(b.LOD==2)printf("block %d,%d  lots %d  triangles %ld\n",I,J,b.Lots.Num(),tris);}
 fclose(f);printf("all %ld\n",total);}
