(() => {
  const archive=document.querySelector('#episode-archive');
  if(!archive)return;
  const collection='https://space.bilibili.com/en/1082340894/lists/1214539?type=season';
  const YT=/^[A-Za-z0-9_-]{11}$/, BILI=/^BV[A-Za-z0-9]{10}$/;
  const node=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;if(text!=null)el.textContent=text;return el};
  function localize(el,zh,en){el.dataset.zh=zh;el.dataset.en=en;el.textContent=document.documentElement.lang==='en'?en:zh;return el}
  function link(url,zh,en){const a=localize(node('a','episode-link'),zh,en);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
  function makeCard(ep){
    const card=node('article','film-card'),cover=node('div','film-cover episode-cover'),copy=node('div','film-content');
    const yt=YT.test(ep.youtube_id||''),bili=BILI.test(ep.bili_id||'');
    const fallback=node('span','film-match','COURTSIDE & BEYOND');
    cover.append(fallback);
    if(yt){
      const img=node('img','episode-thumbnail');img.src='https://i.ytimg.com/vi/'+ep.youtube_id+'/hqdefault.jpg';img.alt='';img.loading='lazy';img.referrerPolicy='no-referrer';
      img.addEventListener('error',()=>img.remove(),{once:true});cover.append(img);
    }
    if(ep.duration)cover.append(node('span','film-time',ep.duration));
    copy.append(localize(node('p','film-label'),'跟着勇士看 NBA','Following the Warriors'));
    copy.append(localize(node('h3',''),String(ep.title_zh||''),String(ep.title_en||ep.title_zh||'')));
    const links=node('div','episode-links');
    if(yt)links.append(link('https://www.youtube.com/watch?v='+ep.youtube_id,'YouTube','YouTube'));
    if(bili)links.append(link('https://www.bilibili.com/video/'+ep.bili_id,'B 站','Bilibili'));
    else links.append(link(collection,'B 站合集','Bilibili collection'));
    copy.append(links);card.append(cover,copy);return card;
  }
  async function read(){
    try{
      const res=await fetch('episodes.json',{cache:'no-store'});
      if(!res.ok)return;
      const data=await res.json();
      if(!Array.isArray(data.episodes)||!data.episodes.length)return;
      const fragment=document.createDocumentFragment();
      for(const ep of data.episodes){if(ep.title_zh&&(YT.test(ep.youtube_id||'')||BILI.test(ep.bili_id||'')))fragment.append(makeCard(ep))}
      if(fragment.childElementCount)archive.replaceChildren(fragment);
    }catch{}
  }
  read();
})();
