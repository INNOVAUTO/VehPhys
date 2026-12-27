// Illustrations use normalized envelope coordinates. Swept area uses the original polygons.
function silhouette(coords,type,body){
 const [a,b,c]=coords.split(' ').map(q=>q.split(',').map(Number));
 const w=Math.hypot(b[0]-a[0],b[1]-a[1]),h=Math.hypot(c[0]-b[0],c[1]-b[1]);
 let s='<g transform="translate('+a.join(' ')+') rotate('+Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI+') scale('+w/100+' '+(-h/60)+')">';
 const rect=(x,y,w,h,col,r=2)=>s+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+col+'"/>';
 const dark='#10293a',metal='#b9d1d7',light='#f5fcfa',amber='#ffb548';
 const axles={chain:[18,75],trailer:[14,28],farm:[23,81],port:[9,25,42,58,75,91],mine:[26,73],rocker:[12,50,88]}[type];
 rect(4,19,92,22,dark,6);
 for(const i of axles){
   rect(i-2,6,4,48,metal);
   const R=type==='farm'&&i===23?19:type==='port'?6:10;
   for(const t of [1,47]){
     rect(i-R,t,2*R,12,dark,3);
     for(let n=-.6;n<=.7;n+=.4)rect(i+n*R,t+2,1,8,'#456075',0)
   }
 }
 if(type==='rocker'){
   rect(19,12,62,36,amber,5);rect(25,15,42,30,dark);
   for(let i=0;i<4;i++)rect(27+10*i,17,8,26,'#38618a',1);
   rect(72,24,17,12,light);rect(82,18,7,24,dark);
 }else if(type==='trailer'||type==='port'){
   rect(1,9,98,42,body,4);rect(4,12,92,36,light);
   for(let i=7;i<94;i+=6)rect(i,14,3,32,metal,1);
   if(type==='port')rect(91,12,6,36,amber)
 }else{
   const heavy=type==='mine',farm=type==='farm',paint=heavy?amber:farm?'#80c74b':body;
   if(heavy){rect(2,6,66,48,amber,4);rect(6,10,57,40,'#9e6019');rect(9,13,52,34,'#cb8732')}
   if(farm){rect(48,20,49,20,paint,6);rect(79,22,12,16,dark)}
   const x=farm?18:heavy?68:54,breadth=heavy?29:42;
   rect(x,12,breadth,36,paint,5);rect(x+3,15,breadth-6,30,dark,4);
   rect(x+6,17,breadth-16,26,light,3);
   rect(x+breadth-8,18,3,24,'#74c3d3',1);
   for(const y of [14,42])rect(x+breadth-3,y,3,4,light,1)
 }
 return s+'</g>'
}
