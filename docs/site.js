(function(){
  // "5 dk önce" gibi göreli zaman
  function goreli(ts){
    var f=Math.floor(Date.now()/1000)-ts;
    if(f<60)return"az önce";
    if(f<3600)return Math.floor(f/60)+" dk önce";
    if(f<86400)return Math.floor(f/3600)+" saat önce";
    if(f<172800)return"dün";
    return null;
  }
  function zamanlar(kok){(kok||document).querySelectorAll("time[data-ts]").forEach(function(t){var g=goreli(+t.dataset.ts);if(g){t.title=t.textContent;t.textContent=g;}});}
  zamanlar();
  // Kayan son dakika şeridi kesintisiz dönsün
  var sd=document.querySelector(".sd-ic");if(sd)sd.innerHTML+=sd.innerHTML;
  // Arama
  var kutu=document.getElementById("ara"),sonuc=document.getElementById("arama-sonuc"),icerik=document.getElementById("icerik"),veri=null;
  if(!kutu)return;
  var kok=kutu.dataset.kok||"";
  function k(s){return(s||"").toLocaleLowerCase("tr");}
  function esc(s){return(s||"").replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
  function goster(q){
    if(!q){sonuc.hidden=true;icerik.hidden=false;return;}
    var b=veri.filter(function(h){return k(h.baslik+" "+h.ozet+" "+h.kaynak).indexOf(k(q))>-1;}).slice(0,60);
    sonuc.innerHTML='<h2 class="sayfa-baslik">“'+esc(q)+'” için '+b.length+' sonuç</h2><div class="izgara genis">'+b.map(function(h){
      return '<article class="kart"><a class="kart-link" target="_blank" rel="noopener nofollow" href="'+esc(h.link)+'"><div class="gorsel">'+(h.gorsel?'<img loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()" src="'+esc(h.gorsel)+'">':'')+'<span class="etiket">'+esc(h.kategori)+'</span></div><div class="kart-govde"><h3>'+esc(h.baslik)+'</h3><p>'+esc(h.ozet)+'</p><div class="meta"><span class="kaynak">'+esc(h.kaynak)+'</span><time data-ts="'+h.zaman+'"></time></div></div></a></article>';
    }).join("")+'</div>';
    zamanlar(sonuc);sonuc.hidden=false;icerik.hidden=true;
  }
  var zm;
  kutu.addEventListener("input",function(){var q=kutu.value.trim();clearTimeout(zm);zm=setTimeout(function(){
    if(veri)return goster(q);
    fetch(kok+"haberler.json").then(function(r){return r.json();}).then(function(d){veri=d;goster(kutu.value.trim());});
  },200);});
})();
