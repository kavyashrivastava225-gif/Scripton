const form=document.querySelector('#extract-form');
const urlInput=document.querySelector('#video-url');
const notice=document.querySelector('#notice');
const result=document.querySelector('#result');
const extractButton=document.querySelector('#extract-button');
const transcriptBox=document.querySelector('#transcript');
let platform='youtube';
let currentTranscript='';

document.querySelectorAll('.platform').forEach(button=>button.addEventListener('click',()=>{
  platform=button.dataset.platform;
  document.querySelectorAll('.platform').forEach(item=>{const active=item===button;item.classList.toggle('active',active);item.setAttribute('aria-selected',String(active))});
  const instagram=platform==='instagram';
  urlInput.placeholder=instagram?'Paste a public Instagram Reel link here...':'Paste your video link here...';
  document.querySelector('#support-hint').innerHTML=instagram?'<b>▣</b> Public Reels · transcribed on this device':'<b>▣</b> Supports long videos (20 min, 1 hour+)';
}));

document.querySelector('#clear-url').addEventListener('click',()=>{urlInput.value='';urlInput.focus()});
document.querySelector('#theme-button').addEventListener('click',()=>{
  const dark=document.body.classList.toggle('dark');
  document.querySelector('#theme-button').textContent=dark?'☾':'☼';
  document.querySelector('#theme-button').setAttribute('aria-pressed',String(dark));
});
document.querySelector('#more-button').addEventListener('click',()=>{
  const menu=document.querySelector('#more-menu');menu.hidden=!menu.hidden;
});

function renderTranscript(data){
  transcriptBox.replaceChildren();
  if(!Array.isArray(data.segments)||!data.segments.length){transcriptBox.textContent=data.transcript;return}
  for(const segment of data.segments){
    const row=document.createElement('div');row.className='caption-line';
    const time=document.createElement('span');time.className='caption-time';time.textContent=segment.start||'00:00';
    const text=document.createElement('span');text.className='caption-text';text.textContent=segment.text;
    row.append(time,text);transcriptBox.append(row);
  }
}

form.addEventListener('submit',async event=>{
  event.preventDefault();result.hidden=true;notice.hidden=false;notice.className='notice loading';
  notice.textContent=platform==='instagram'?'Preparing the public Reel for local speech recognition…':'Checking the video and looking for captions…';
  extractButton.disabled=true;extractButton.innerHTML='Extracting…';
  try{
    const response=await fetch('/api/transcript',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:urlInput.value.trim()})});
    const data=await response.json();if(!response.ok)throw new Error(data.detail||'Could not extract a transcript from this video.');
    currentTranscript=data.transcript;renderTranscript(data);
    document.querySelector('#video-title').textContent=data.title||`${data.platform} transcript`;
    document.querySelector('#platform-label').textContent=data.platform||platform;
    const isInstagram=data.platform==='Instagram';
    document.querySelector('#platform-icon').className=isInstagram?'instagram-logo':'youtube-logo';
    document.querySelector('#platform-icon').textContent=isInstagram?'◎':'▶';
    document.querySelector('#video-fallback').hidden=Boolean(data.thumbnail);
    const thumbnail=document.querySelector('#video-thumb');thumbnail.hidden=!data.thumbnail;if(data.thumbnail)thumbnail.src=data.thumbnail;
    document.querySelector('#word-count').textContent=`${data.word_count.toLocaleString()} words`;
    const duration=document.querySelector('#duration');duration.hidden=!data.duration;if(data.duration)duration.textContent=data.duration;
    document.querySelector('#more-menu').hidden=true;
    notice.hidden=true;result.hidden=false;result.scrollIntoView({behavior:'smooth',block:'nearest'});
  }catch(error){notice.className='notice';notice.textContent=error.message||'Something went wrong. Please try again.'}
  finally{extractButton.disabled=false;extractButton.innerHTML='Extract transcript <span>→</span>'}
});

async function copyText(text){
  await navigator.clipboard.writeText(text);
  const button=document.querySelector('#copy-button');button.innerHTML='<span class="copy-icon">✓</span> Copied';
  setTimeout(()=>button.innerHTML='<span class="copy-icon">▢</span> Copy',1400);
}
document.querySelector('#copy-button').addEventListener('click',async()=>{
  if(!currentTranscript)return;
  try{await copyText(currentTranscript)}catch{notice.hidden=false;notice.className='notice';notice.textContent='Clipboard access is unavailable. Select and copy the transcript instead.'}
});
document.querySelector('#copy-plain-button').addEventListener('click',async()=>{
  const plain=[...transcriptBox.querySelectorAll('.caption-text')].map(node=>node.textContent).join('\n');
  try{await copyText(plain||currentTranscript);document.querySelector('#more-menu').hidden=true}catch{notice.hidden=false;notice.className='notice';notice.textContent='Clipboard access is unavailable. Select and copy the transcript instead.'}
});
document.querySelector('#download-button').addEventListener('click',()=>{
  if(!currentTranscript)return;
  const blob=new Blob([currentTranscript],{type:'text/plain;charset=utf-8'}),link=document.createElement('a');
  link.href=URL.createObjectURL(blob);link.download='scripton-transcript.txt';link.click();URL.revokeObjectURL(link.href);
});
document.querySelector('#another-button').addEventListener('click',()=>{result.hidden=true;urlInput.value='';urlInput.focus();window.scrollTo({top:0,behavior:'smooth'})});
