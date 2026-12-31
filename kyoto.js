document.querySelectorAll('[data-fallback-image]').forEach(img=>{
  const fallback=()=>{img.hidden=true};
  img.addEventListener('error',fallback,{once:true});
  if(img.complete&&!img.naturalWidth)fallback();
});
