const el=id=>document.getElementById(id)
function update(){
 if(el('profit')){
 const [m,s,p]=['monthly','setup','profit'].map(k=>el(k).valueAsNumber)
 if([...document.querySelectorAll('input')].some(i=>!i.validity.valid||!i.value)){el('result').textContent='Check your inputs';el('cost').textContent='Enter nonnegative costs and a positive profit.';return}
 const cents=Math.round(m*100)*12+Math.round(s*100),sales=Math.ceil(cents/Math.round(p*100))
 el('result').textContent=sales+' extra sale'+(sales===1?'':'s')
 el('cost').textContent='€'+(cents/100).toFixed(2)+' total cost in year one · €'+(cents/1200).toFixed(2)+' monthly average'
 }else if(el('biz')){
 const [b,c,s]=['biz','city','service'].map(k=>el(k).value.trim()||el(k).placeholder)
 const headline=s+' in '+c
 el('headline').textContent=headline
 el('subtitle').textContent=b+' · '+c
 el('bio').textContent=[b,s,c,el('action').textContent+' ↓'].join(' • ').length<=150?[b,s,c,el('action').textContent+' ↓'].join(' • '):headline+' • '+el('action').textContent+' ↓'
 el('brief').textContent='Create a mobile-friendly website in English for '+b+' in '+c+'. Lead with “'+headline+'” and a “'+el('action').textContent+'” button. '+el('brief').dataset.tips+' Leave placeholders for any unknown details.'
 }}
document.querySelectorAll('input').forEach(i=>i.oninput=update)
document.querySelectorAll('button[data-copy]').forEach(btn=>btn.onclick=async()=>{let target=el(btn.dataset.copy),label=btn.textContent;try{await navigator.clipboard.writeText(target.textContent);btn.textContent='Copied ✓'}catch{let r=document.createRange();r.selectNodeContents(target);getSelection().removeAllRanges();getSelection().addRange(r);btn.textContent='Select Copy'}setTimeout(()=>btn.textContent=label,1800)})
update()
