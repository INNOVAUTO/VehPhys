// Body geometry in the local frame. Contact coordinates and forces come from W01.
function drawCar(a,world,project,mode,psi){
 const panel=(v,color)=>line(v.map(p=>world(...p)),color,1,true);
 const strip=(x1,x2,w1,w2,z1,z2,color)=>panel([[x1,w1,z1],[x2,w2,z2],[x2,-w2,z2],[x1,-w1,z1]],color);
 const blend=(a,b,c)=>{let f=g.createLinearGradient(398,88,505,308);f.addColorStop(0,a);f.addColorStop(.54,b);f.addColorStop(1,c);return f};
 const paint=blend('#f1fffa','#58e0c1','#08867e'),glass=blend('#88aabc','#183e54','#081d30');
 const rim='#132d3c',ice='#eaffff';
 g.save();g.lineJoin='round';g.lineCap='round';
 const outline=[[2.02,.54],[1.82,.81],[1.25,.88],[-1.65,.88],[-2.2,.79],[-2.34,.52],[-2.34,-.52],[-2.2,-.79],[-1.65,-.88],[1.25,-.88],[1.82,-.81],[2.02,-.54]];
 g.shadowColor='#102f4480';g.shadowBlur=19;g.shadowOffsetY=12;
 panel(outline.map(([u,v])=>[u,v,.11]),rim);g.shadowColor='transparent';
 function tire(j){
   const [X,Y]=a.sites[j],t=psi+(j<2?a.angle:0),h=a.height[j];
   const point=(u,v,z)=>project(X+u*Math.cos(t)-v*Math.sin(t),Y+u*Math.sin(t)+v*Math.cos(t),h+z);
   if(!mode){
     line([[-.31,-.135],[.31,-.135],[.31,.135],[-.31,.135]].map(([u,v])=>point(u,v,0)),rim,4,true);
     for(const k of [-1,1])line([point(-.18,k*.08,0),point(.18,k*.08,0)],'#6a8791',2);
   }else{
     for(const [r,col] of [[.31,'#0b2132'],[.204,'#cee0e4'],[.156,'#355262'],[.062,'#85eee1']]){
       line(Array.from({length:33},(_,i)=>point(r*Math.cos(i*Math.PI/16),-.15,.31+r*Math.sin(i*Math.PI/16))),col,1,true)
     }
   }
 }
 if(mode){tire(0);tire(2)}
 const edge=outline.map(([u,v])=>[u,v,.63]);
 if(mode)for(let j=5;j<12;j++){
   const p=edge[j],q=edge[(j+1)%12];
   panel([p,q,[q[0],q[1],.21],[p[0],p[1],.21]],j<10?'#08756f':'#0c9b8b')
 }
 panel(edge,paint);
 if(mode){tire(1);tire(3)}else for(let i=0;i<4;i++)tire(i);
 for(const side of [1,-1]){
   const path=(v,col,w)=>line(v.map(([u,b,z])=>world(u,side*b,z)),col,w);
   path([[1.75,.74,.66],[1.93,.56,.66],[1.95,.25,.66]],ice,mode?4:7);
   path([[-2.23,.69,.67],[-2.28,.48,.67],[-2.28,.1,.67]],'#fa5434',mode?4:7);
   path([[1.78,.54,.68],[.94,.62,.69]],'#188e82',1.6);
   path([[.48,.75,.74],[.42,.99,.74]],rim,6);
   path([[-1.94,.7,.69],[-1.32,.62,1.08],[.16,.62,1.09],[.87,.69,.69]],rim,3);
   panel([[-1.97,side*.74,.67],[-1.32,side*.61,1.08],[.16,side*.61,1.09],[.86,side*.74,.67]],glass);
   path([[-.67,.71,.69],[-.67,.62,1.08]],rim,4)
 }
 strip(-2,-1.29,.71,.59,.68,1.09,glass);
 strip(.13,.9,.6,.71,1.09,.68,glass);
 strip(-1.32,.14,.59,.59,1.1,1.1,paint);
 strip(-1.17,-.015,.49,.49,1.115,1.115,glass);
 strip(-.67,-.62,.49,.49,1.12,1.12,rim);
 if(mode)strip(2.03,2.03,.47,.4,.45,.29,rim);
 a.sites.forEach(([X,Y],j)=>{
   const p=project(X,Y,a.height[j]),q=project(X-Math.sin(psi)*a.fy[j]/800,Y+Math.cos(psi)*a.fy[j]/800,a.height[j]);
   line([p,q],'#ff6c28',5);
 });
 g.restore()
}
