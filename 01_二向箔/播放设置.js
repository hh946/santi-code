// 播放设置：底部播放条、倍速、自动重播、自由视角都由 ../lib/预览播放器.js 提供。
window.PREVIEW = {
  versions: [
    ['二向箔', '太阳系被二向箔压成一幅画', '二向箔.html'],
  ],
  freeSpeed: 5,   // 自由视角初始移动速度（滚轮可调）
};
document.body.appendChild(Object.assign(document.createElement('script'), { src: '../lib/预览播放器.js' }));
