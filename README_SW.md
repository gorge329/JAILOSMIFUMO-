# JAILOSMIFUMO – Mfumo wa malipo (nusu otomatiki)

## Bei zilizowekwa
- Azimio la kazi: TSh 3,000
- Andalio la somo: TSh 3,000
- Ratiba ya shule: TSh 6,000
- Ratiba ya darasa: TSh 2,500
- Ratiba ya somo: TSh 2,500
- Ratiba ya mwalimu: TSh 3,000
- Namba ya malipo: 0765438439

## Muundo
- `frontend/index.html`: nakala ya faili ulilopakia, pamoja na script ya malipo itaongezwa baada ya kusanidi API URL.
- `frontend/payment-config.js`: URL ya backend ya Render.
- `frontend/payment-gate.js`: dirisha la malipo na udhibiti wa uchapishaji.
- `frontend/admin.html`: ukurasa wa msimamizi wa kukagua maombi na kutoa code.
- `backend/app.py`: FastAPI backend.
- `render.yaml`: usanidi wa Render Blueprint (weka kwenye root ya repository ya backend).
- `backend/render.yaml`: nakala ya usanidi huo.

## Muhimu kabla ya kutumia
1. Weka folda `backend/` na faili `render.yaml` kwenye repository ya backend; `render.yaml` ibaki kwenye root ya repository. Kisha deploy Blueprint hiyo kwenye Render.
2. Weka `ADMIN_PASSWORD` imara kwenye Render. `SECRET_KEY` itazalishwa na Render.
3. Weka `PAYMENT_NUMBER=0765438439`.
4. Nakili URL ya backend ya Render na uweke kwenye `frontend/payment-config.js` badala ya `https://WEKA-JINA-LA-SERVICE.onrender.com`.
5. Baada ya kupata URL ya Render, ibadilishe ndani ya `payment-config.js`. Faili la `index.html` tayari limeunganishwa na script zote mbili.
6. Pakia `index.html`, `payment-config.js`, `payment-gate.js` na `admin.html` pamoja kwenye GitHub Pages repository.
7. Fungua `admin.html` kwenye browser ili kuingia Admin Panel. Tumia `ADMIN_PASSWORD` uliyoweka Render.

## Mtiririko wa malipo
Mtumiaji anaandaa nyaraka bure. Anapochapisha, anaweka jina la mlipaji, simu na transaction reference. Ombi linaonekana Admin Panel. Msimamizi akihakiki muamala halisi, anabonyeza "Thibitisha na toa code". Backend inazalisha code ya kipekee. Mtumiaji anaingiza code na kupata ruhusa ya uchapishaji ya saa 24 kwenye session ya browser.

## Usalama na mipaka
- Usimthibitishie mtu malipo kwa kuona screenshot pekee; hakiki muamala kwenye akaunti/rekodi ya kupokea fedha.
- Admin password na SECRET_KEY ziwekwe kama environment variables; usiziweke kwenye HTML au GitHub.
- CORS `*` ni rahisi kwa kuanza; production unaweza kubadilisha `CORS_ORIGINS` kuwa domain halisi ya GitHub Pages.
- Uthibitishaji wa server hulinda utoaji wa code. Hata hivyo, kwa sababu nyaraka hutengenezwa na kuchapishwa ndani ya browser, mtumiaji mwenye ujuzi anaweza kukwepa JavaScript ya ukurasa au kuchapisha kwa njia nyingine. Huu ni udhibiti wa kawaida wa matumizi, si DRM isiyoweza kuvunjwa. Kuzuia kabisa kunahitaji rendering ya nyaraka upande wa server.
- SQLite ni kwa majaribio tu. Render config inatumia PostgreSQL ili rekodi zisipotee baada ya restart.

## Jaribio la backend kabla ya kuunganisha
`cd backend && pip install -r requirements.txt && ADMIN_PASSWORD='weka-nenosiri' SECRET_KEY='weka-secret-ndefu' uvicorn app:app --reload`
Kisha fungua `/docs` au `/api/health`.
