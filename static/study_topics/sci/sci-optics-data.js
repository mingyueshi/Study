/* su4-1 光沿直线传播。长度单位分别为厘米和米。 */
'use strict';
const SCI_OPTICS = {
  pinhole: {
    title: '小孔成像',
    prompt: '请孩子猜一猜，从箭尖橙点发出的光穿过小孔后，会落在光屏的哪里？',
    guesses: {above: '中线上方', level: '正好同高', below: '中线下方'},
    height: 6,
    lift: {label: '箭头中心', min: -4, max: 4, initial: 0},
    object: {label: '物距', min: 15, max: 24, initial: 20},
    screen: {label: '屏距', min: 12, max: 24, initial: 20},
    challenge: '家长把箭头往上移，请孩子指着光线说说像往哪儿走。换孩子操作，能让像比物体大吗？',
    model: '箭头高 6 厘米。物距是物体到小孔的距离，屏距是小孔到光屏的距离。每个点都有光穿过小孔，图中只追踪两端。像高等于物高乘以屏距再除以物距。这里把小孔看成一个点，忽略亮度和模糊程度。',
    source: {title: '麻省理工学院 · 小孔与成像比例', url: 'https://visionbook.mit.edu/imaging.html'},
  },
  shadow: {
    title: '影子有多长',
    prompt: '先留下一次影子，猜猜太阳升高后它会变长还是变短。拖动图里的太阳试一试。',
    angle: {label: '太阳高度角', min: 20, max: 80, initial: 35},
    challenge: '家长报一个目标，让影子和杆子一样长。孩子调好角度后，换边看看影长会变吗？',
    model: '一根 1 米高的细杆直立在水平地面上。太阳高度角是阳光与水平面的夹角。把阳光看作平行光，沿着擦过杆顶的光线就能找到影子的末端。图标表示来光方向，影长由角度算出，不是户外实测值。',
    source: {title: '康奈尔大学 · 太阳高度角与影长', url: 'https://es.aap.cornell.edu/ESCourseReader/sun-paths-shading.html'},
  },
};
if (typeof module !== 'undefined') module.exports = SCI_OPTICS;
