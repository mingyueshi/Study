/* 水滴图鉴与早餐图卡。坐标原点在插图中心，外层视野与无障碍说明由活动提供。 */
'use strict';
(() => {
  const series=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
  const p=(d,fill,stroke='none',width=3)=>`<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  const line=(d,color,width=3)=>p(d,'none',color,width);
  const dot=(x,y,r,fill,stroke='none',width=2)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
  const at=(x,y,a,s,art)=>`<g transform="translate(${x} ${y}) rotate(${a}) scale(${s})">${art}</g>`;
  const flecks=(points,color)=>points.map(([x,y,r=2])=>dot(x,y,r,color)).join('');
  const pearl=(x,y,r)=>dot(x,y,r,'#efffff','#4badbd',1.7)+dot(x+r*.18,y+r*.18,r*.55,'#a2e6e6');
  const nucleus=(x,y,r)=>dot(x,y,r,'#a07dd6','#543580',2.3)+dot(x+r*.25,y+r*.22,r*.55,'#7450a5')+
    dot(x-r*.28,y-r*.38,r*.25,'#eadcf7');
  const teal='#174e66';

  function slipper(frame){
    // 平滑轮廓上的纤毛沿局部法线向外，三帧只改变末端偏转。
    const outline=[[-58,-3],[-50,-19],[-28,-29],[1,-32],[28,-27],[47,-17],[59,-1],
      [54,17],[37,27],[17,28],[-1,20],[-18,23],[-39,19],[-53,11]];
    const n=outline.length;
    const midpoint=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];
    const end=outline.map((v,i)=>midpoint(v,outline[(i+1)%n]));
    let path='M'+end[n-1], fringe='';
    outline.forEach(([cx,cy],i)=>{
      const [ax,ay]=end[(i+n-1)%n],[bx,by]=end[i];
      path+='Q'+cx+' '+cy+' '+bx+' '+by;
      for(let j=0;j<4;j++){
        const t=j/4,u=1-t;
        const x=u*u*ax+2*u*t*cx+t*t*bx,y=u*u*ay+2*u*t*cy+t*t*by;
        const dx=u*(cx-ax)+t*(bx-cx),dy=u*(cy-ay)+t*(by-cy);
        const tilt=Math.round(Math.atan2(dy,dx)*180/Math.PI);
        const k=Math.round(5*Math.sin((i+j/4)*1.5+frame*2.1));
        fringe+=at(x.toFixed(1),y.toFixed(1),tilt,1,line(`M0 0Q0-5 ${k} -9`,teal,1.9));
      }
    });
    path+='Z';
    const star=series(7,i=>at(0,0,i*360/7,1,line('M0-3V-10','#245879',2)))+dot(0,0,5,'#e6ffff',teal,1.5);
    return at(0,0,-12,1,fringe+p(path,'#5fc8d1',teal,3.4)+
      p('M-50-5C-42-30 11-34 39-13Q58 2 37 16Q21 23 8 12Q1 8-12 13C-30 17-48 9-50-5Z','#9ce5dc')+
      line('M-42-13Q-30-22-14-22','#eafff4',4)+line('M-4 19Q24 11 36 0M4 18Q26 16 39 3','#2487a0',2)+
      p('M-13-3C-16-15 7-19 13-7C19 5 3 1-2 6Q-11 10-13-3Z','#8068b7','#4b438a',2.3)+
      dot(12,7,3.7,'#594a99')+at(-36,-2,0,.85,star)+at(41,-1,0,.8,star)+
      pearl(-19,7,5.5)+pearl(25,-11,6)+
      flecks([[-23,-11],[-6,-20,2.7],[18,-18],[40,14],[-36,11,2.3],[25,20],[21,-1]],'#277e89'));
  }

  function amoeba(frame){
    const shapes=[
      'M-45-19C-71-31-50-53-27-37S-2-20 13-39C38-67 55-38 39-23S53-7 61 1C75 20 47 20 33 19S31 43 17 49C-7 58-1 26-22 31C-53 45-66 30-47 15S-21-7-45-19Z',
      'M-52-6C-76-23-58-40-36-27S-19-32-12-45C-3-61 20-57 18-38S26-17 44-23C72-32 65 0 47 5S21 15 34 29C56 53 29 58 9 39S-11 23-27 41C-49 59-54 39-42 21S-32 9-52-6Z',
      'M-42-14C-53-29-41-55-21-38S-6-18 6-37C28-65 38-40 33-25S46-16 55-16C73-14 69 3 49 7S33 19 47 30C61 49 37 52 20 38S0 24-7 40C-15 59-41 57-31 34S-38 19-53 20C-71 20-68 6-55 1S-36-3-42-14Z',
    ];
    const d=shapes[frame];
    return p(d,'#79d8db','#1b6179',3.3)+at(-2,-2,0,.84,p(d,'#b5f0e3'))+
      line('M-25-10Q-18-21-8-21','#fff',4)+nucleus(-10,-1,13)+pearl(20,-4,9)+pearl(14,16,5)+
      flecks([[-23,10,3],[-14,18],[7,-14],[24,9,2.5],[-3,-18,3],[4,24],[0,14,2.5],[28,-13]],'#3b999f');
  }
  function alga(){
    return dot(0,0,50,'#beeb92','#1d6255',3.4)+dot(0,1,43,'#ebf7b4','#568d48',2.2)+
      p('M-29-24C-5-45 1-11 24-27C41-36 50 21 14 36C-26 52-56 3-29-24Z','#64b862','#378248',2)+
      p('M-34-12Q-12 7 16 2T35-3C26 42-28 42-34-12Z','#369753')+
      line('M-26 7Q-17 17-7 18M-22 17Q-12 26 3 25M17 11L29 5M18 19L26 15','#8ada75',3)+
      dot(10,17,9,'#ddec8c','#306f46',2)+nucleus(-3,-5,10)+
      line('M-38-20Q-29-38-14-40','#fbffea',5)+dot(-39,-10,3,'white');
  }
  function rods(){
    const body=p('M-19-13H19C37-13 37 13 19 13H-19C-37 13-37-13-19-13Z','#ef8557','#8a393e',3)+
      p('M-19-10H18Q32-9 27 3Q20 8-15 6Q-33 6-19-10Z','#ffbc71')+
      line('M-20-6H-7','#fff4ce',3)+line('M-11 2Q-3-6 1 0T12-2','#ab4945',2)+
      flecks([[-18,3],[19,0],[10,6,1.4]],'#a44739');
    return at(-28,-18,-38,1,body)+at(32,-19,36,.91,body)+at(4,25,-13,1.2,body);
  }
  function yeast(){
    const cell=p('M0-41C37-41 43 34 4 40C-40 47-46-39 0-41Z','#ecb4d9','#683d79',3)+
      p('M0-34C30-29 32 27 3 31C-24 35-36-31 0-34Z','#fae2cf','#ba739d',2)+
      pearl(-5,-10,15)+nucleus(7,13,10)+line('M-19-21Q-15-30-7-31','#fff',4)+
      flecks([[14,-10,3],[-15,15],[-11,22,3],[16,-1]],'#cf7897');
    return at(-19,7,-24,1,cell)+at(24,-23,35,.67,cell)+at(38,22,-25,.46,cell);
  }
  function virus(){
    return series(12,i=>at(0,0,i*30,1,line('M0-38V-51','#52397f',5)+dot(0,-53,5.1,'#b598ed','#4c3b85',2.5)))+
      dot(0,0,42,'#8865c4','#473674',3)+dot(0,0,35,'#e9dcfa','#483669',2)+
      series(12,i=>at(0,0,i*30,1,p('M-9-37L0-41 9-37 5-31-5-31Z',i%2?'#cabdf3':'#ab8ce0','#604096',1.4)))+
      line('M-18-12C-13-27 17-20 7-12C-4-5-28 3-19 10S21-23 21-6S-20 21-5 22Q7 24 20 12','#a54473',4.5);
  }
  function leaf(){
    return p('M-36 32Q-61 1-19-31L-18-23Q0-39 55-43Q49-17 36-6L44-9C29 28-5 44-36 32Z','#ffc861','#884734',3.6)+
      p('M-36 32Q12-12 54-42Q48-17 34-5L41-6Q19 40-36 32Z','#e98840')+
      line('M-57 46Q-36 39-15 14T49-39M-16 15Q-22 3-14-12M4-5Q3-18 12-28M1-2Q14 0 27-5M-23 23Q-5 26 13 14','#914731',3)+
      flecks([[-32,9],[-29,2,3],[20,-23],[23,5,2.6]],'#b75129');
  }
  const shadow='<ellipse cx="0" cy="51" rx="51" ry="7" fill="#295682" opacity=".13"/>';
  function bread(spots){
    const shape='M-43-7C-62-16-57-51-22-51Q-11-51 0-46Q13-51 24-51C55-51 62-18 44-7V37Q44 47 34 47H-33Q-43 47-43 37Z';
    return shadow+p(shape,'#d87935','#793e26',3.7)+at(0,-1,0,.83,p(shape,'#ffdc91','#fcac50',4))+
      line('M-36-22Q-37-36-21-37M-31 10V29','#fff1c9',4)+
      [[-20,-23,6],[0,-18,4],[24,-28,5],[15,-7,4],[-17,9,3],[3,13,7],[24,20,4],[-20,26,5]].map(([x,y,r])=>
        dot(x,y,r,'#c68240')+dot(x,y+1,r*.79,'#e6a853')).join('')+
      (spots?[[19,-16,1],[6,-4,.7],[33,-7,.48],[-20,17,.56]].map(([x,y,s])=>at(x,y,0,s,
        dot(0,0,12,'#dfe8c8')+series(10,i=>at(0,0,36*i,1,dot(0,-7,i%2?4:3,'#65806b')))+
        dot(0,0,8,'#375a51')+flecks([[-2,-4],[4,1,2.5],[-3,3]],'#799688'))).join(''):'');
  }
  function bottle(dark){
    const border=dark?'#583332':'#704b28', cap=dark?'#d84854':'#158b7f';
    const shape=dark?'M-14-41H14V-26Q31-19 31-5V42Q31 52 21 52H-21Q-31 52-31 42V-5Q-31-19-14-26Z':
      'M-11-41H11V-24C11-7 47-16 41 25Q39 52 25 52H-25Q-39 52-41 25C-47-16-11-7-11-24Z';
    const logo=dark?at(0,16,-32,1,p('M-14-1C-13-14 13-14 14-1S-16 15-14-1Z','#ffcf63','#985326',2)+line('M-5 3Q0-3 6 2','#965223',2.5)):
      at(0,15,25,1,p('M0-16C-4-9-12 0-12 5A12 11 0 0 0 12 5C12 0 4-9 0-16Z','#fabc41','#a55528',2.4)+line('M-5 3Q-6 7-2 9','white',3));
    return shadow+p(shape,dark?'#ac7565':'#ffe888',border,3.5)+
      (dark?p('M-28-9H28V42Q28 49 20 49H-20Q-28 49-28 42Z','#523335'):
        p('M-36 4H36Q43 30 29 48H-29Q-43 30-36 4Z','#e59025'))+
      p('M-16-56H16V-39H-16Z',cap,border,3)+line('M-10-51V-44M-4-51V-44M2-51V-44','#ffffff99',2.5)+
      line('M-7-34V-27M-15-20L-21-15','#fff8d9',3)+
      (dark?p('M-29-3Q0 1 29-3V35Q0 40-29 35Z','#e04439'):
        p('M-38 7Q0 3 38 7V32Q0 38-38 32Z','#158b7f'))+
      dot(0,16,19,'#fffad7',border,2.5)+logo+line(dark?'M-24 3V27':'M-32 5L-30 23','#ffffff9c',5);
  }
  function milk(){
    return shadow+p('M-48-30H48L37 42Q34 55 0 55T-37 42Z','#f8fdff',teal,3)+
      p('M-45-23L-36 40Q0 55 36 40L45-23Z','#318bc6')+
      p('M26-22L21 44 36 40 45-23Z','#1e6eac')+
      line('M-37-15L-32 24','#9ddff7',5)+
      p('M-53-36V-26C-52-3 52-3 53-26V-36Z','#bbe7f4',teal,3)+
      '<ellipse cy="-36" rx="53" ry="17" fill="#fff" stroke="#174e66" stroke-width="3"/>'+
      p('M-39-34Q-21-39-10-47Q0-55 8-44T36-31Q0-16-39-34Z','#d4ebf6')+
      p('M-34-33Q-7-36-7-50Q8-44 28-34Q3-24-34-33Z','white')+
      dot(0,15,21,'#faffff')+
      p('M0 0C-4 9-12 13-12 19A12 11 0 0 0 12 19C12 13 4 9 0 0Z','#7bd1eb',teal,2)+line('M-6 18Q-6 22-2 23','white',2.5);
  }
  const drawings={slipper,amoeba,alga,rod:rods,yeast,virus,leaf,bread:()=>bread(false),mold:()=>bread(true),milk,soy:()=>bottle(true),vinegar:()=>bottle(false)};
  function draw(id,frame=0){
    if(!Object.hasOwn(drawings,id))return '';
    const t=[0,1,2].includes(frame)?frame:0;
    return `<g stroke-linejoin="round" stroke-linecap="round">${drawings[id](t)}</g>`;
  }
  if(typeof window!=='undefined')window.MicrobeArt={draw};
  if(typeof module!=='undefined')module.exports={draw};
})();
