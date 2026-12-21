/* Mock helper waktu-solat-v1.js — bentuk data ikut serah tugas seksyen 7 */
(function(){
  var T = { imsak:'05:36', subuh:'05:46', syuruk:'07:00', dhuha:'07:25', zohor:'13:07', asar:'16:30', maghrib:'19:09', isyak:'20:22' };
  function pad(n){ return String(n).padStart(2,'0'); }
  function addDays(k, n){
    var d = new Date(k + 'T12:00:00+08:00'); d = new Date(d.getTime() + n * 86400000);
    var p = new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Kuala_Lumpur'}).format(d); return p;
  }
  function row(k){ var r = { date:k }; for (var x in T) r[x] = T[x]; return r; }
  /* Hijri di sini rekaan untuk ujian sahaja (bukan takwim sebenar). Dis 2026/Jan 2027 guna bulan lain
     supaya ujian lintas tahun dapat bezakan data hari lama dengan data hari baharu. */
  var hari = { '2026-11-25':[4,'Jamadilakhir'], '2026-11-26':[5,'Jamadilakhir'], '2026-11-27':[6,'Jamadilakhir'], '2026-11-28':[7,'Jamadilakhir'],
               '2026-12-31':[20,'Rejab'], '2027-01-01':[21,'Rejab'], '2027-01-02':[22,'Rejab'] };
  function hijri(k, plus){ var h = hari[k] || [10,'Jamadilakhir'], n = h[0] + plus; return { formatted: n + ' ' + h[1] + ' 1448H', raw: n }; }
  window.__ujiPanggil = [];   /* uji.py semak tarikh yang diminta (cth muat semula bila tukar tahun) */
  window.WaktuSolat = {
    date: function(k){ window.__ujiPanggil.push(k); return Promise.resolve({ times: row(k), hijri_today: hijri(k,0), hijri_maghrib: hijri(k,1), area_label:'Zon SGR03', source_short:'JAKIM e-Solat' }); },
    addDays: addDays,
    toDates: function(r){ var o = {}; ['imsak','subuh','syuruk','dhuha','zohor','asar','maghrib','isyak'].forEach(function(x){ o[x] = new Date(r.date + 'T' + r[x] + ':00+08:00'); }); return o; },
    hijriNow: function(data, now){ var m = new Date(data.times.date + 'T' + data.times.maghrib + ':00+08:00'); return now >= m ? data.hijri_maghrib : data.hijri_today; },
    label: function(data){ return data.area_label; },
    source: function(data, o){ return data.source_short; }
  };
})();
