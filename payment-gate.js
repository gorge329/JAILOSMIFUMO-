/* JAILOSMIFUMO payment gate v1.0. API URL is set in payment-config.js */
(function () {
  'use strict';
  var API = (window.JAILOS_API_BASE || '').replace(/\/$/, '');
  var nativePrint = window.print.bind(window);
  var prices = {
    azimio: 3000, andalio: 3000, ratiba_shule: 6000,
    ratiba_darasa: 2500, ratiba_somo: 2500, ratiba_mwalimu: 3000
  };
  var names = {
    azimio: 'Azimio la kazi', andalio: 'Andalio la somo',
    ratiba_shule: 'Ratiba ya shule', ratiba_darasa: 'Ratiba ya darasa',
    ratiba_somo: 'Ratiba ya somo', ratiba_mwalimu: 'Ratiba ya mwalimu'
  };
  var busy = false, allowNativeUntil = 0;
  function api(path, options) {
    if (!API) return Promise.reject(new Error('Anwani ya backend haijawekwa. Tafadhali wasiliana na msimamizi.'));
    options = options || {}; options.headers = Object.assign({'Content-Type':'application/json'}, options.headers || {});
    return fetch(API + path, options).then(function (r) {
      return r.json().catch(function(){return {};}).then(function (data) {
        if (!r.ok) throw new Error(data.detail || data.message || ('Hitilafu ya seva (' + r.status + ')'));
        return data;
      });
    });
  }
  function activeProduct() {
    var view = document.querySelector('.view.on');
    if (!view) return null;
    if (view.id === 'v-azimio') return 'azimio';
    if (view.id === 'v-andalio') return 'andalio';
    if (view.id === 'v-ratiba') {
      var selected = document.querySelector('#rModes button:not(.sec)');
      var mode = selected && selected.getAttribute('data-m');
      return ({k:'ratiba_shule',c:'ratiba_darasa',s:'ratiba_somo',m:'ratiba_mwalimu'})[mode || 'k'] || 'ratiba_shule';
    }
    return null; // seating plan and other areas are not part of this price list
  }
  function unlocked(product) {
    try {
      var item = JSON.parse(sessionStorage.getItem('jailos_unlock_' + product) || 'null');
      return !!(item && item.until > Date.now() && item.token);
    } catch (_) { return false; }
  }
  function ask(label, required) {
    var value = window.prompt(label);
    if (value === null) return null;
    value = value.trim();
    if (required && !value) { alert('Tafadhali jaza taarifa hii.'); return ask(label, required); }
    return value;
  }
  function unlock(product) {
    if (busy) return Promise.resolve(false);
    if (unlocked(product)) return Promise.resolve(true);
    busy = true;
    var amount = prices[product];
    var info = 'KUCHAPISHA: ' + names[product] + '\nBei: TSh ' + amount.toLocaleString('en-US') +
      '\nNamba ya malipo: 0765438439\n\nLipa kwanza, kisha weka taarifa za muamala.';
    alert(info);
    var payer = ask('Andika jina la aliyelipa:', true);
    if (!payer) { busy = false; return Promise.resolve(false); }
    var phone = ask('Andika namba ya simu iliyotumika kulipa:', true);
    if (!phone) { busy = false; return Promise.resolve(false); }
    var ref = ask('Andika namba ya muamala (Transaction ID):', true);
    if (!ref) { busy = false; return Promise.resolve(false); }
    return api('/api/payment-requests', {method:'POST', body:JSON.stringify({product:product,payer_name:payer,payer_phone:phone,transaction_ref:ref})})
      .then(function (created) {
        alert('Ombi limetumwa. Namba ya ombi: ' + created.payment_id + '\nSubiri msimamizi athibitishe malipo. Usifunge ukurasa huu.');
        return new Promise(function(resolve) {
          var tries = 0;
          var timer = setInterval(function () {
            tries++;
            api('/api/payment-requests/' + encodeURIComponent(created.payment_id)).then(function (status) {
              if (status.status === 'approved') {
                clearInterval(timer);
                var code = status.code;
                var entered = ask('Malipo yamethibitishwa! Code yako ni: ' + code + '\n\nIngiza code hiyo kuthibitisha:', true);
                if (!entered) { resolve(false); return; }
                api('/api/redeem', {method:'POST',body:JSON.stringify({payment_id:created.payment_id,code:entered})})
                  .then(function (grant) {
                    sessionStorage.setItem('jailos_unlock_' + product, JSON.stringify({token:grant.access_token,until:Date.now()+grant.expires_in*1000}));
                    alert('Uchapishaji wa ' + names[product] + ' umefunguliwa.'); resolve(true);
                  }).catch(function(e){alert(e.message);resolve(false);});
              } else if (status.status === 'rejected') {
                clearInterval(timer); alert(status.message || 'Malipo hayajathibitishwa.'); resolve(false);
              } else if (tries >= 180) {
                clearInterval(timer); alert('Uhakiki bado unaendelea. Ombi lako: ' + created.payment_id + '. Jaribu tena baadaye kwa msaada wa msimamizi.'); resolve(false);
              }
            }).catch(function(e){ if(tries>=180){clearInterval(timer);alert(e.message);resolve(false);} });
          }, 5000);
        });
      }).catch(function(e){ alert(e.message); return false; })
      .then(function(ok){busy=false;return ok;},function(){busy=false;return false;});
  }
  // Standard print calls: intercept only the five paid document types.
  window.print = function () {
    if (Date.now() < allowNativeUntil) return nativePrint();
    var product = activeProduct();
    if (!product) return nativePrint();
    if (unlocked(product)) return nativePrint();
    unlock(product).then(function(ok){ if(ok) nativePrint(); });
  };
  // The custom print-preview dialog captured the native print function earlier;
  // gate its final button before the original click handler can run.
  document.addEventListener('click', function (event) {
    var button = event.target && event.target.closest ? event.target.closest('#rwGo') : null;
    if (!button) return;
    var product = activeProduct();
    if (!product || unlocked(product)) return;
    event.preventDefault(); event.stopPropagation(); event.stopImmediatePropagation();
    unlock(product).then(function(ok){
      if (ok) { allowNativeUntil = Date.now() + 2500; button.click(); setTimeout(function(){allowNativeUntil=0;},2600); }
    });
  }, true);
  window.JAILOSPayment = {prices:prices, activeProduct:activeProduct};
})();
