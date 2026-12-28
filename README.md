# OpenCég

**Nyílt forráskódú, magyar vállalati átvilágítás.** V0.4 – hordozható helyi kiadás, nem az OPTEN teljes adatbázisának másolata.

A cél, hogy a vállalkozások, újságírók, kutatók és beszerzők előfizetés nélkül, azonosítható forrásokból végezhessenek vállalati átvilágítást. A nyilvános alappálya nem használ AI-szolgáltatást, fiókot vagy fizetős API-kulcsot. A teljes közhiteles gépi cégadat-hozzáférés külön [Egyedi Megállapodás](https://ceginformaciosszolgalat.kormany.hu/egyedi-megallapodas) alapján lehetséges, havonta elszámolt díjakkal; ez nincs bekötve és nem szükséges az ingyenes alappályához. A cégnév és a törzsszám alapján célzott lekérdezéseket végez; nem gyűjt egész nemzeti adatbázisokat.

![Az OpenCég első kiadásának felülete, fiktív példa](docs/preview.png)

## Letöltés – saját gépre, ingyenesen

**[Letölthető asztali csomagok a GitHub Releases oldalon](https://github.com/kalmardani/openceg/releases/latest).** Az architektúrádnak megfelelő kiadást válaszd:
- Windows x64: `OpenCeg-Windows-x64.zip`, kicsomagolás után `OpenCeg.exe`.
- macOS Apple Silicon: `OpenCeg-macOS-arm64.zip`; Intel: `OpenCeg-macOS-x64.zip`, kicsomagolás után az `OpenCeg.app`.
- Linux x64 / ARM64: a megfelelő `OpenCeg-Linux-*.tar.gz`, kicsomagolás után az `OpenCeg` futtatható állomány.

Az app automatikusan megnyitja az alapértelmezett böngészőben a helyi felületet, egy szabad `127.0.0.1` porton. Nem telepít rendszerszolgáltatást, nem nyit nyilvános webportot, nem kér előfizetést, AI API-kulcsot vagy Python-telepítést. A Bezárás gomb leállítja a helyi szervert. Minden célplatformon az adott build tényleges futtatási smoke tesztje után kerül fel a csomag.

A macOS alkalmazás ad-hoc aláírt, nem Apple Developer ID-val notarizált; a Windows kiadás nem kereskedelmi Authenticode-aláírásos. A rendszer esetleg megakadályozza az indítást: ilyenkor ne kapcsold ki a védelmi funkciókat, használd a következő, dokumentált forráskódos telepítést vagy egy későbbi aláírt kiadást. Minden csomaghoz SHA-256 ellenőrzőösszeg tartozik.

### Valós idejű és helyi adatok

Minden új átvilágításkor a program élő lekérdezést végez a rendelkezésre álló NAV, TED, GLEIF és VIES forrásokból. Egyes NAV-listák havonta/negyedévente frissített közzétételek, ezért a friss lekérdezés nem jelent valós idejű hivatalos adatállapotot; a forrásdátum mindig látható. A helyi CORDIS-index első letöltése és későbbi frissítése a webfelület **EU projektadatok frissítése** gombjával kezdeményezhető (kb. 100 MB, nem kell előfizetés).

### Saját cégadatbázis

A **Mentés a gépre** gombbal helyi SQLite-adatbázisba menthető minden átvilágítás, az importált bizonyítékokkal és a lekérdezés dátumával együtt. Nincs felhőszinkron vagy megosztás. A **Saját cégadatbázis** panelen a mentések kereshetők és visszanyithatók, két mentett állapot összehasonlítható (azonos cég: változások; két cég: közös évekből származó pénzügyi mutatók). A helyi mentés nem központi cégadat-állomány vagy közhiteles cégjegyzék, hanem a felhasználó saját jelentésarchívuma. A mentések a felhasználó gépén a `~/.local/share/openceg/portfolio.sqlite3` fájlban találhatók, külön menthetők.

## Gyors kezdés forráskódból (macOS / Linux)

Python 3.9+ és internetkapcsolat szükséges.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m openceg.server
```

Böngésző: http://127.0.0.1:8765. Windows alatt a `.venv\Scripts\python.exe` használható.

Parancssori üzemmód:

```sh
.venv/bin/python -m openceg "OTP Bank Nyrt." 10537914-4-44 --registration-number 01-10-041585 --since 2026-01-01
```

Az alkalmazás cégnév és magyar adószám alapján működik. A cégjegyzékszám opcionális, a LEI-azonosítás megerősítéséhez szükséges. A LEI-névkeresés csak LEI-vel rendelkező szervezeteket talál. A webes felületen a **Fiktív példa** gomb hálózati kérés nélkül mutatja meg a jelentést.

## Hivatalos magyar iratok – hozzáférés a saját gépről

1. Nyisd meg az alkalmazásban a **Hivatalos iratok beszerzése** részt.
2. [IM Cégportál](https://cegportal.im.gov.hu/frontend/ceginformacio/ceg): keresés cégnév/adószám/cégjegyzékszám alapján; válaszd a megfelelő cégrekordot. Ha az új felület nem töltődik be, a [régi ingyenes e-cégjegyzék](https://www.e-cegjegyzek.hu/?cegkereses) is elérhető. Válaszd az ingyenes **Tárolt cégkivonatot**, és mentsd PDF-ként. A tárolt kivonat tájékoztató, nem közhiteles okirat; az adatállapot dátumát megőrizzük.
3. [IM e-beszámoló](https://e-beszamolo.im.gov.hu/oldal/kezdolap/): másold be az adószám első 8 számjegyét; szükség esetén végezd el az emberi ellenőrzést, olvasd el és fogadd el a portál feltételeit. Nyisd meg a kiválasztott év beszámolójának **nyomtatási nézetét**, mentsd PDF-ként. A kiegészítő melléklet önmagában nem elegendő.
4. Válaszd ki az OpenCégben a dokumentumtípust, és töltsd be a helyi PDF-et. A program kiolvassa a cégazonosítókat, összeveti azokat a megadott céggel, a pénzügyi adatokat automatikusan forintra normalizálja, ellenőrzi az adózott eredmény egyezését a mérleg és eredménykimutatás között, és megőrzi a tételsor/oldalszám bizonyítékát. Több év külön PDF-je importálható. Eltérő vagy módosított dokumentumoknál nincs csendes felülírás.
5. Az importált iratokból a felhasználó saját adatainak áttekintéséhez jelentést exportálhat. A PDF-feldolgozás csak a saját gépen történik, a nyers dokumentum nem kerül a GitHub-repositoryba vagy külső szolgáltatásba.

A keresőoldalakon emberi/botellenőrzés lehet. A program nem automatizálja ezek megoldását, nem gyűjt tömegesen, nem kerül meg korlátozást. Az [e-beszámoló felhasználási feltételei](https://e-beszamolo.im.gov.hu/oldal/kezdolap/) a hitelezővédelmi célú, nem tömeges használatot engedik; az [ingyenes céginformáció útmutatója](https://www.e-cegjegyzek.hu/html/ceginformacio.htm?v=032) ismerteti a cégjegyzék egyedi keresését és a letölthető kivonatokat. A felhasználó által importált PDF formátumát és belső egyezéseit ellenőrizzük, de eredetiségét vagy aktualitását nem hitelesítjük. A beszámolókhoz jelenleg az egyedi, naptári éves, HUF OBR-nyomtatványok támogatottak (éves, egyszerűsített, mikrogazdálkodói, akár többoldalas); más formátum visszautasítható. Kézi bevitel továbbra is lehetséges.

## Opcionális NAV Online Számla API

Az [Online Számla v3 hivatalos API-ja](https://github.com/nav-gov-hu/Online-Invoice) a `queryTaxpayer` műveleten keresztül ellenőrzi a belföldi adószámot; szervezeti adóalanynál visszaadhat nevet, adószámot, székhelyet. **Ez nem DÁP-API, és nem teljes cégjegyzék.** Saját, jogosult NAV Online Számla technikai felhasználó szükséges. Az OpenCég csak ezt az olvasási műveletet használja, nem kér számlaadatot és nem küld be számlát. Külön, legkisebb szükséges jogosultságú technikai fiók javasolt a [hivatalos NAV felületen](https://onlineszamla.nav.gov.hu/).

**Biztonságos, egyszeri helyi beállítás** az operációs rendszer kulcstárával (opcionális függőség):

```sh
.venv/bin/python -m pip install keyring
.venv/bin/python -m openceg.nav_taxpayer configure
OPENCEG_NAV_KEYRING=1 .venv/bin/python -m openceg.server
```

A konfiguráló program interaktívan kéri a saját adószám első 8 számjegyét, a technikai felhasználónevet, jelszót és XML-aláírókulcsot, és a felhasználó OS-kulcstárába írja. Csak felismert macOS Keychain / Windows Credential Locker / Linux Secret Service vagy KWallet backend engedélyezett, fájlalapú kulcstár nem. A böngészőfelület nem kéri a titkokat, az alkalmazás nem naplózza őket és nem adja tovább a NAV-on kívül. Alternatívaként az adott folyamatban a `OPENCEG_NAV_LOGIN`, `OPENCEG_NAV_PASSWORD`, `OPENCEG_NAV_SIGNING_KEY`, `OPENCEG_NAV_OWN_TAX` környezeti változókkal adható meg a konfiguráció. A változókat titokkezelőből vagy biztonságos interaktív shellben állítsd be; ne írd a git-repositoryba. Új technikai fiók nélkül az adapter inaktív. Az adapter szintetikus request-signature és response teszteken ellenőrzött, valódi technikai fiókkal történő próba még szükséges. Ne küldd el a jelszót chatben vagy hibajegyben.

## DÁP, KAÜ és bírósági iratok

A [DÁP eAzonosítás/HAASZ](https://szeusz.gov.hu/szeusz/EAZONHAASZ) csatlakozás külön szolgáltatói és műszaki megállapodás alapján a felhasználó azonosítására és hozzájárulásos adatátadására szolgál. Nem olyan univerzális hozzáférési token, amely más állami szolgáltatásokhoz vagy tetszőleges vállalatok nyilvántartási adataihoz hozzáférést ad. Az alkalmazás nem kér DÁP PIN-t, nem másol vagy tárol KAÜ-munkamenetsütiket, és nem hív nem dokumentált állami belső interfészt.

Az [e-cégbetekintés](https://eakta.birosag.hu/Cegbetekintes/) hivatalos, nyilvános cégiratkeresője DÁP/Ügyfélkapu+ bejelentkezéssel 24 óránként legfeljebb 100 keresést enged. A munkamenet élettartamát a szolgáltató szabályozza; egy alkalommal ugyanazon hivatalos böngészőmunkamenetben több egyedi irat kereshető, amíg engedélyezett. E-szignó szükséges lehet a letöltött elektronikus iratok megtekintéséhez. Az OpenCég jelenleg közvetlen linket biztosít, nem automatikus bírósági iratlekérdezést; nem találtunk dokumentált nyilvános bírósági cégirat API-t. Az IM közhiteles XML-adatszolgáltatása külön, díjköteles egyedi megállapodással integrálható.

## CORDIS: EU-s kutatási projektek saját helyi indexből

A [CORDIS szolgáltatás](https://cordis.europa.eu/about/services/en) a Horizon 2020 (2014–2020) és Horizon Europe (2021–2027) projekt- és résztvevői adatállományait nyílt gépi formátumban publikálja. Az OpenCég csak a magyar szervezeti részvételi rekordokat és az azokhoz tartozó projektmezőket indexeli, az adatokat nem tárolja központilag. Helyi, felhasználói opció, nincs külső API-kulcs:

```sh
.venv/bin/python -m openceg.cordis refresh
```

A frissítés a két hivatalos ZIP-et letölti (összesen körülbelül 100 MB), ellenőrzi a katalógusban közzétett forrást és licencet, létrehozza a néhány MB-os SQLite-indexet a `~/.cache/openceg/cordis.sqlite3` helyen. Az indexképzés ellenőrzi a táblákat, a projektazonosítókat, megőrzi a forrásdátumot, SHA-256 ujjlenyomatot és a katalóguslinket. Az adatállomány a felhasználó saját gépén marad. A következő cégátvilágítás helyből olvassa, nem tölti le ismét az egész állományt. Havonta frissíthető, 90 nap után a találatot elavult forrásként jelöli. Pontos adószám-egyezés külön a névjelölttől; nincs automatikus támogatási összesítés vagy teljes projektösszeg téves hozzárendelése.

Forrás: CORDIS, © Európai Unió; [Horizon Europe katalógus](https://data.europa.eu/data/datasets/cordis-eu-research-projects-under-horizon-europe-2021-2027), [Horizon 2020 katalógus](https://data.europa.eu/data/datasets/cordish2020projects), az Európai Bizottság [2011/833/EU újrahasznosítási határozata](https://eur-lex.europa.eu/eli/dec/2011/833/oj). A publikált EU-hozzájárulás nem szükségszerűen tényleges kifizetés. A [Financial Transparency System](https://ec.europa.eu/budget/financial-transparency-system/) további EU-támogatásokat és szerződéseket fed le, külön kereséssel; jelenleg kézi út, nem automatikus API.

## Mit tud most?

- NAV nagy összegű adóhiány: negyedéves XLS, adószám-egyezés, adatállapot és fájl-ujjlenyomat.
- NAV 180 napos nagy adótartozás: hivatalos vállalati PDF, sor- és oldalszám, sorfolytonosság-ellenőrzés.
- TED közbeszerzési hirdetményjelöltek: név és törzsszám szerinti lekérdezés, forráslink; nem téveszti össze a találatot a tényleges nyertes szerződéssel.
- GLEIF LEI-névkeresés, bejegyzési azonosító, LEI státusz, rendelkezésre álló számviteli anyavállalati kapcsolat vagy jelentési kivétel.
- Két hivatalos NAV munkaügyi XLSX-lista: be nem jelentett foglalkoztatás és rendezetlen munkaügyi kapcsolatok, pontos céges adószám szerint.
- CORDIS Horizon 2020 és Horizon Europe helyi index, ha a felhasználó letöltötte.
- Opcionális NAV Online Számla belföldi adózó-API, saját technikai felhasználóval.
- Bírósági e-cégbetekintés hivatalos böngészős elérése DÁP/Ügyfélkapu+ bejelentkezéssel.
- VIES közösségi áfa-azonosító ellenőrzése a hivatalos SOAP API-n (nem belföldi adószám-ellenőrzés).
- Automatikus helyi PDF-import a Tárolt cégkivonathoz és az OBR-beszámolóhoz: tételsor-bizonyíték, SHA-256 és szervezeti adatok.
- Beszámolóadatok kézi rögzítése (nettó árbevétel, adózott eredmény, saját tőke, forrás), eredményhányad, növekedés és veszteséges évek.
- További hivatalos forrásokhoz vezető ellenőrzőlista: e-cégjegyzék, e-beszámoló, Cégközlöny, NAV, VIES, EKR, szerződéstár, KIF, GVH.
- Kézzel igazolt vállalati kapcsolatok, forráshivatkozás, JSON-export és böngészőből nyomtatás/PDF.
- Minden sikertelen lekérdezés külön látható. A nincs találat csak a vizsgált adatforrás, időszak és keresési feltétel keretében értelmezhető.

## Források és korlátok

| Forrás | Elérés | Pontos szerep |
|---|---|---|
| [NAV adóhiány](https://nav.gov.hu/kozadat/egyedi_kozzeteteli_lista/3.-nagy-osszegu-adohiannyal-erintett-adozok) | automatikus XLS | közzétett negyedéves nagy adóhiány |
| [NAV adótartozás](https://nav.gov.hu/adatbazisok/adoslista/hiany_hatralek_1201188187115/adotartozasrendelkezoadozoknem/nemmagan180) | automatikus PDF | 180 napon át fennálló nagy adótartozás, nem teljes tartozásállomány |
| [TED](https://docs.ted.europa.eu/api/latest/search.html) | hivatalos nyílt API | közzétett hirdetmények; első 25 jelölt, teljes találatszám külön |
| [GLEIF](https://www.gleif.org/en/lei-data/gleif-api) | hivatalos nyílt API | LEI-vel rendelkező jogi személyek; nem teljes magyar cégjegyzék |
| [NAV foglalkoztatási listák](https://nav.gov.hu/adatbazisok/benemjelentett) | két automatikus XLSX | közzétett hatósági döntések, nem általános munkaügyi értékelés |
| [NAV Online Számla](https://github.com/nav-gov-hu/Online-Invoice) | opcionális hitelesített API | belföldi adószám, szervezeti név és cím |
| [CORDIS](https://cordis.europa.eu/about/services/en) | két hivatalos CSV ZIP, saját helyi index | magyar szervezetek EU kutatási projektjei |
| [E-cégbetekintés](https://eakta.birosag.hu/Cegbetekintes/) | DÁP/Ügyfélkapu+ saját munkamenet | nyilvános cégiratok, nincs automatikus API |
| [FTS](https://ec.europa.eu/budget/financial-transparency-system/) | kézi portál | EU-támogatások, szerződések |
| [VIES](https://ec.europa.eu/taxation_customs/vies/checkVatService.wsdl) | hivatalos SOAP API | közösségi áfa-regisztráció |
| [e-beszámoló](https://e-beszamolo.im.gov.hu/oldal/kezdolap/) | egyedi böngészős letöltés és automatikus helyi PDF-import | hivatalos mérleg és eredménykimutatás |
| [IM Cégportál](https://cegportal.im.gov.hu/frontend/ceginformacio/ceg) / [e-cégjegyzék](https://www.e-cegjegyzek.hu/) | egyedi böngészős letöltés és automatikus helyi PDF-import | kivonat szerinti cégjegyzéki adatok, nem élő státusz |
| [IM adathozzáférés](https://ceginformaciosszolgalat.kormany.hu/hozzaferes-a-cegadatbazishoz) | megállapodásos hozzáférés | tömeges és történeti cégadatok, külön feltételekkel |

Az open-source licenc a **szoftverre** vonatkozik, nem ad újrafelhasználási vagy továbbértékesítési jogot bármely harmadik fél adatbázisára. Nyilvános felület nem mindig jelent tömegesen újraközölhető adatot. A program nem kerül meg belépést, CAPTCHA-t, lekérdezési korlátozást vagy fizetőfalat. A lokális alkalmazás nem tárol központi adatbázist, nem használ követőket. A külső források megkapják a lekérdezett cégnév/adószám/nyilvános azonosító szükséges részét. Az exportok megosztásáról a felhasználó dönt.

## A teljes OPTEN-alternatíva fejlesztési útja

1. **Adat-hozzáférési kapu**: az IM cégadatok esetében nyílt újrahasznosítható forrás vagy hivatalos [megállapodás](https://ceginformaciosszolgalat.kormany.hu/disztributori-megallapodas); a beszámolóadatok automatizált hozzáférési és újraközlési feltételeinek tisztázása. Nem szabad fizetős adatokat másolni vagy kétes eredetű, kiszivárgott adatbázist használni.
2. **Teljes cégazonosítás**: név, alternatív nevek, cégjegyzékszám, adószám, TEÁOR, székhely, jogi státusz, évfordulók; bitemporális modell a hatályosság és lekérdezés idejéhez.
3. **Pénzügyi adatbázis**: beszámolók egységesítése; deviza, ezer Ft/Ft egység, időszak, konszolidált/egyedi jelleg, javított beszámolók, saját tőke, likviditás, adósság, árbevétel és létszám. Független visszaellenőrzés.
4. **Cégkapcsolati háló**: időbélyegzett jogi személyek, tulajdonosi és vezetői szerepek megfelelő jogalappal; forrás és bizonyosság minden élen; valódi tulajdonosi arányok, adatvédelmi korlátozások.
5. **Hazai hatósági integráció**: EKR exportok, Cégközlöny, GVH, NAV egyes adatbázisok és közpénzügyi adatforrások engedélyezett kapcsolatai. Időbeli változások, adatfrissítés és bizonyítékváltozás-figyelés.
6. **Helyi munkafolyamat:** saját gépen tárolt vállalati jelentések, állapotok és azonos éves pénzügyi mutatók összevetése már elérhető; automatikus változásfigyelés további fejlesztés, forráskorrekciók, mobilbarát helyi felület, dokumentált API, semleges pénzügyi indikátorok. Nincs központi adatgyűjtés vagy nyilvános webhosztolás.
7. **Kiadási kapu**: független mintaellenőrzés kis- és nagyvállalatok, azonos nevű cégek, megszűnt cégek, hiányzó rekordok és téves találatok esetében; forrásonkénti lefedettségmérés. Csak igazolt funkcióknál állítható kiváltás.

## Fejlesztés

```sh
.venv/bin/python -m unittest discover -s tests -v
```

API: GET /health, GET /api/search?name=..., POST /api/check (JSON: name, tax_id, registration_number, since), POST /api/import (JSON: kind: registry vagy accounts, pdf: Base64, tax_id, registration_number), GET /api/portfolio, GET /api/snapshot?id=..., POST /api/save (report objektum), POST /api/compare (first és second jelentésazonosítók), GET /api/cordis-status, POST /api/cordis-refresh. A kiszolgáló csak loopback címen indul; nem production webszerver. A projekt MIT licencű. A projekt célja tartósan helyi, saját célú használat; nem tervezünk központi nyilvános webszolgáltatást.

### Saját, importálható nyílt cégjegyzéki index

A fejlesztői importformátum NDJSON (UTF-8), első sora az adatforrás metaadata, a további sorok egy-egy jogi személy cégrekordjai. A böngészőből helyi fájlként importálható, illetve fejlesztőknek a `python -m openceg.registry_index import adat.jsonl` parancs is használható. A következő teljes, újabb állomány atomikusan lecseréli a korábbit; hibás vagy hiányos állomány esetén a régi adatok maradnak meg. A metaadatok felhasználói állítások, az app nem hitelesíti a kiadó azonosságát.

Első sor kötelező mezői: `format` (openceg-registry/1), `source_url`, `source_name`, `license` (CC0-1.0 vagy CC-BY-4.0), `coverage` (full vagy partial), `as_of` (ISO dátum), `count` (rekordok száma). A további sorok kötelező mezői: `registration_number` és `name`; opcionális: `tax_id`, `status`, `legal_form`, `registered_office`, `registration_date`, `nace`, `status_date`. A rekordok mezőértékei szövegek. Egy rekord egy cégjegyzékszám. Ismeretlen mezők elutasításra kerülnek.

**Ez az importáló nem jelenti azt, hogy már elérhető lenne a teljes magyar cégjegyzék.** A magyar HVD-forrás hivatalos, díjmentes API-ja és letölthető állománya egyelőre nincs igazolva. A rendelet hivatalos szövege: [EU 2023/138, 5.1–5.2. mellékleti pont](https://eur-lex.europa.eu/legal-content/HU/TXT/?uri=CELEX:32023R0138). A tényleges hivatalos adatséma megismerésekor külön konvertert kell készíteni. Az import tesztelése szintetikus adatokkal történt; ilyen adatokat nem telepítünk a felhasználók gépére.
