// ভিজিটর গোনা: এলোমেলো নম্বর আর পাতার নাম ছাড়া কিছু পাঠায় না।
(function () {
  var s = document.currentScript.dataset;
  if (navigator.webdriver || location.protocol === "file:") return;
  try {
    if (localStorage.getItem("bp_code")) return; // মালিকের নিজের দেখা গোনা হয় না
    var v = localStorage.getItem("bp_id");
    if (!v) localStorage.setItem("bp_id", v = crypto.randomUUID ? crypto.randomUUID() :
      "10000000-1000-4000-8000-100000000000".replace(/[018]/g, function (c) {
        return (c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> c / 4).toString(16); }));
    fetch(s.url + "/rest/v1/rpc/bp_hit", { method: "POST", keepalive: true,
      headers: { apikey: s.key, "Content-Type": "application/json" },
      body: JSON.stringify({ v: v, p: s.page, a: navigator.userAgent.indexOf("BongoPatrikaApp") > -1 }) }).catch(function () {});
  } catch (e) {}
})();
