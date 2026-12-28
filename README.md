# OpenCég

**Nyílt forráskódú, magyar vállalati átvilágítás.** V0.2 – működő helyi kiadás, nem az OPTEN teljes adatbázisának másolata.

A cél, hogy a vállalkozások, újságírók, kutatók és beszerzők előfizetés nélkül, azonosítható forrásokból végezhessenek vállalati átvilágítást. A program nem használ AI-szolgáltatást, fiókot vagy fizetős API-kulcsot. A teljes közhiteles gépi cégadat-hozzáférés külön [Egyedi Megállapodás](https://ceginformaciosszolgalat.kormany.hu/egyedi-megallapodas) alapján lehetséges, havonta elszámolt díjakkal; ez nincs bekötve és nem szükséges az ingyenes alappályához. A cégnév és a törzsszám alapján célzott lekérdezéseket végez; nem gyűjt egész nemzeti adatbázisokat.

![Az OpenCég első kiadásának felülete, fiktív példa](docs/preview.png)

## Gyors kezdés (macOS / Linux)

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

## Mit tud most?

- NAV nagy összegű adóhiány: negyedéves XLS, adószám-egyezés, adatállapot és fájl-ujjlenyomat.
- NAV 180 napos nagy adótartozás: hivatalos vállalati PDF, sor- és oldalszám, sorfolytonosság-ellenőrzés.
- TED közbeszerzési hirdetményjelöltek: név és törzsszám szerinti lekérdezés, forráslink; nem téveszti össze a találatot a tényleges nyertes szerződéssel.
- GLEIF LEI-névkeresés, bejegyzési azonosító, LEI státusz, rendelkezésre álló számviteli anyavállalati kapcsolat vagy jelentési kivétel.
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
6. **Helyi munkafolyamat:** saját gépen tárolt, jóváhagyott vállalati jelentések és változásfigyelés, forráskorrekciók, mobilbarát helyi felület, dokumentált API, semleges pénzügyi indikátorok. Nincs központi adatgyűjtés vagy nyilvános webhosztolás.
7. **Kiadási kapu**: független mintaellenőrzés kis- és nagyvállalatok, azonos nevű cégek, megszűnt cégek, hiányzó rekordok és téves találatok esetében; forrásonkénti lefedettségmérés. Csak igazolt funkcióknál állítható kiváltás.

## Fejlesztés

```sh
.venv/bin/python -m unittest discover -s tests -v
```

API: GET /health, GET /api/search?name=..., POST /api/check (JSON: name, tax_id, registration_number, since), POST /api/import (JSON: kind: registry vagy accounts, pdf: Base64, tax_id, registration_number). A kiszolgáló csak loopback címen indul; nem production webszerver. A projekt MIT licencű. A projekt célja tartósan helyi, saját célú használat; nem tervezünk központi nyilvános webszolgáltatást.
