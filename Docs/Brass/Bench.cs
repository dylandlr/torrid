using UnityEngine;
using UnityEditor.SceneManagement;
using System.IO;
public static class Bench {
 static Vector3 ReadPoint(BinaryReader f){
  float x=f.ReadSingle(), y=f.ReadSingle(), z=f.ReadSingle();
  return new Vector3(x,z,y);
 }
 public static void Render(){
  string root=Path.GetFullPath(Path.Combine(Application.dataPath,".."));
  Debug.Log(SystemInfo.graphicsDeviceName);
  for(int k=0;k<16;k++){
   EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
   RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
   RenderSettings.ambientLight=new Color(.35f,.39f,.42f);
   Camera cam=new GameObject("Studio").AddComponent<Camera>();
   using(var f=new BinaryReader(File.OpenRead(Path.Combine(root,k.ToString("00")+".bin")))){
    cam.transform.position=ReadPoint(f);cam.transform.LookAt(ReadPoint(f));
    cam.orthographic=true;cam.orthographicSize=f.ReadSingle()*.31f;
    int count=f.ReadInt32();
    for(int j=0;j<count;j++){
     var obj=new GameObject("Part"+j);
     var mat=new Material(Shader.Find("Standard"));
     mat.color=new Color(f.ReadSingle(),f.ReadSingle(),f.ReadSingle()).gamma;
     mat.SetFloat("_Glossiness",.47f);
     int n=f.ReadInt32()*3;
     var v=new Vector3[n];var normals=new Vector3[n];var t=new int[n];
     for(int a=0;a<n;a++){
      v[a]=ReadPoint(f);normals[a]=ReadPoint(f);
      t[a]=a+(a%3==0?0:(a%3==1?1:-1));
     }
     var m=new Mesh();m.indexFormat=UnityEngine.Rendering.IndexFormat.UInt32;
     m.vertices=v;m.normals=normals;m.triangles=t;
     obj.AddComponent<MeshFilter>().sharedMesh=m;
     obj.AddComponent<MeshRenderer>().sharedMaterial=mat;
    }
   }
   foreach(var p in new[]{new Vector3(-4,6,-5),new Vector3(2,4,5)}){
    Light l=new GameObject("Lamp").AddComponent<Light>();
    l.type=LightType.Directional;l.transform.forward=-p.normalized;
    l.intensity=p.x<0?.85f:.40f;
    if(p.x<0)l.shadows=LightShadows.Soft;
   }
   var rt=new RenderTexture(1800,1116,24);rt.antiAliasing=4;
   cam.targetTexture=rt;cam.aspect=1000f/620;cam.Render();RenderTexture.active=rt;
   var tex=new Texture2D(1800,1116,TextureFormat.RGB24,false);
   tex.ReadPixels(new Rect(0,0,1800,1116),0,0);tex.Apply();
   File.WriteAllBytes(Path.Combine(root,"../../Docs/Brass/Bench/U"+k.ToString("00")+".jpg"),tex.EncodeToJPG(95));
   RenderTexture.active=null;cam.targetTexture=null;rt.Release();Object.DestroyImmediate(tex);
  }
 }
}
