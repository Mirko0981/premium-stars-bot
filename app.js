const tg=window.Telegram?.WebApp; tg?.ready(); tg?.expand();
const initData=tg?.initData||"";
const headers={"Content-Type":"application/json","X-Telegram-Init-Data":initData};
let selected=null;
const $=id=>document.getElementById(id);
async function api(path,opts={}){const r=await fetch(path,{...opts,headers:{...headers,...opts.headers}});const j=await r.json();if(!r.ok)throw Error(j.detail||"Xatolik");return j}
function card(x,kind){return `<button class="item" data-kind="${kind}" data-slug="${x.slug}"><div class="emoji">${x.emoji}</div><div class="name">${x.name}</div><div class="sub">Batafsil / buyurtma</div></button>`}
async function init(){try{const c=await api("/api/catalog");$("digital").innerHTML=c.digital.map(x=>card(x,"digital")).join("");$("games").innerHTML=c.games.map(x=>card(x,"game")).join("");const m=await api("/api/me");$("hello").textContent=m.user.first_name||"Xush kelibsiz";if(m.admin)document.querySelectorAll(".admin-only").forEach(x=>x.classList.remove("hidden"));}catch(e){$("notice").textContent="Mini Appni Telegram ichidan oching. "+e.message}}
document.addEventListener("click",e=>{const b=e.target.closest(".item");if(b){selected={kind:b.dataset.kind,slug:b.dataset.slug};const title=b.querySelector(".name").textContent;$("modal-title").textContent=title;$("modal-desc").textContent=selected.kind==="game"?"O‘yin paketini va akkaunt ma’lumotini kiriting.":"Mahsulot bo‘yicha buyurtma so‘rovi";$("modal").classList.remove("hidden");$("result").textContent="";}});
$("close").onclick=()=>$("modal").classList.add("hidden");
$("submit").onclick=async()=>{try{const r=await api("/api/orders",{method:"POST",body:JSON.stringify({category:selected.slug,product:$("product").value,player_data:{id:$("player").value,extra:$("extra").value},quantity:Number($("qty").value)})});$("result").textContent=r.message+" ID: "+r.order_id;}catch(e){$("result").textContent=e.message}};
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{document.querySelectorAll(".tab").forEach(x=>x.classList.remove("active"));document.querySelectorAll(".page").forEach(x=>x.classList.remove("active"));b.classList.add("active");$(b.dataset.tab).classList.add("active");if(b.dataset.tab==="orders")loadMy();if(b.dataset.tab==="admin")loadAdmin()});
async function loadMy(){try{const d=await api("/api/my-orders");$("myorders").innerHTML=d.orders.map(orderHtml).join("")||"Hozircha buyurtma yo‘q";}catch(e){$("myorders").textContent=e.message}}
function orderHtml(o){return `<div class="order"><b>${o.category}</b> — ${o.product||"Mahsulot"}<br>ID: ${o._id}<br>Status: ${o.status}<br>${new Date(o.created_at).toLocaleString("uz-UZ")}</div>`}
async function loadAdmin(){try{const d=await api("/api/admin/orders");$("adminorders").innerHTML=d.orders.map(o=>orderHtml(o)+`<div class="admin-actions"><button onclick="setStatus('${o._id}','processing')">Jarayonda</button><button onclick="setStatus('${o._id}','completed')">Bajarildi</button><button onclick="setStatus('${o._id}','cancelled')">Bekor</button></div>`).join("")||"Buyurtmalar yo‘q";}catch(e){$("adminorders").textContent=e.message}}
window.setStatus=async(id,status)=>{try{await api("/api/admin/orders/"+id,{method:"PATCH",body:JSON.stringify({status})});loadAdmin()}catch(e){alert(e.message)}};
$("refresh").onclick=loadAdmin;$("balance").onclick=async()=>{try{$("apistatus").textContent=JSON.stringify(await api("/api/admin/market/balance"),null,2)}catch(e){$("apistatus").textContent=e.message}};
init();
