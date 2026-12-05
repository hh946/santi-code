// 播放设置：底部播放条、倍速、自动重播、自由视角都由 ../lib/预览播放器.js 提供。
window.PREVIEW = {
  versions: [
    ['人列计算机', '三千万秦军组成一台计算机', '人列计算机.html'],
  ],
  freeSpeed: 50,   // 自由视角初始移动速度（滚轮可调）
};
document.body.appendChild(Object.assign(document.createElement('script'), { src: '../lib/预览播放器.js' }));
