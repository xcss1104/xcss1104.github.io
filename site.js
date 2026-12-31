(() => {
  const language = document.getElementById('language');
  let active = 'zh';
  const setLanguage = (lang) => {
    active = lang;
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
    document.querySelectorAll('[data-zh][data-en]').forEach((el) => { el.textContent = el.dataset[lang]; });
    language.setAttribute('aria-label', lang === 'zh' ? 'Switch language to English' : '切换到中文');
    language.innerHTML = lang === 'zh' ? 'EN <span>／</span> 中文' : '中文 <span>／</span> EN';
    try { localStorage.setItem('cnb-language', lang); } catch {}
  };
  language.addEventListener('click', () => setLanguage(active === 'zh' ? 'en' : 'zh'));
  try { if (localStorage.getItem('cnb-language') === 'en') setLanguage('en'); } catch {}
})();

(() => {
  const dialog = document.getElementById('wechat-dialog');
  const open = document.getElementById('wechat-open');
  const close = document.getElementById('wechat-close');
  if (!dialog || !open || !close) return;
  open.addEventListener('click', () => dialog.showModal());
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) {
      const r = dialog.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
    }
  });
})();
