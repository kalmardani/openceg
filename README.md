# OpenCég

**Nyílt forráskódú, magyar vállalati átvilágítás.** V0.1 – működő helyi kiadás, nem az OPTEN teljes adatbázisának másolata.

A cél, hogy a vállalkozások, újságírók, kutatók és beszerzők előfizetés nélkül, azonosítható forrásokból végezhessenek vállalati átvilágítást. A program nem használ AI-szolgáltatást, fiókot vagy fizetős API-kulcsot. A cégnév és a törzsszám alapján célzott lekérdezéseket végez; nem gyűjt egész nemzeti adatbázisokat.

![Az OpenCég felülete, fiktív példa](docs/preview.png)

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

## Mit tud most?

- NAV nagy összegű adóhiány: negyedéves XLS, adószám-egyezés, adatállapot és fájl-ujjlenyomat.
- NAV 180 napos nagy adótartozás: hivatalos vállalati PDF, sor- és oldalszám, sorfolytonosság-ellenőrzés.
- TED közbeszerzési hirdetményjelöltek: név és törzsszám szerinti lekérdezés, forráslink; nem téveszti össze a találatot a tényleges nyertes szerződéssel.
- GLEIF LEI-névkeresés, bejegyzési azonosító, LEI státusz, rendelkezésre álló számviteli anyavállalati kapcsolat vagy jelentési kivétel.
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
| [e-beszámoló](https://e-beszamolo.im.gov.hu/oldal/kezdolap/) | kézi, még nincs adapter | hivatalos mérleg és eredménykimutatás |
| [e-cégjegyzék](https://www.e-cegjegyzek.hu/) | kézi, még nincs adapter | jogi státusz és cégjegyzéki adatok |
| [IM adathozzáférés](https://ceginformaciosszolgalat.kormany.hu/hozzaferes-a-cegadatbazishoz) | megállapodásos hozzáférés | tömeges és történeti cégadatok, külön feltételekkel |

Az open-source licenc a **szoftverre** vonatkozik, nem ad újrafelhasználási vagy továbbértékesítési jogot bármely harmadik fél adatbázisára. Nyilvános felület nem mindig jelent tömegesen újraközölhető adatot. A program nem kerül meg belépést, CAPTCHA-t, lekérdezési korlátozást vagy fizetőfalat. A lokális alkalmazás nem tárol központi adatbázist, nem használ követőket. A külső források megkapják a lekérdezett cégnév/adószám/nyilvános azonosító szükséges részét. Az exportok megosztásáról a felhasználó dönt.

## A teljes OPTEN-alternatíva fejlesztési útja

1. **Adat-hozzáférési kapu**: az IM cégadatok esetében nyílt újrahasznosítható forrás vagy hivatalos [megállapodás](https://ceginformaciosszolgalat.kormany.hu/disztributori-megallapodas); a beszámolóadatok automatizált hozzáférési és újraközlési feltételeinek tisztázása. Nem szabad fizetős adatokat másolni vagy kétes eredetű, kiszivárgott adatbázist használni.
2. **Teljes cégazonosítás**: név, alternatív nevek, cégjegyzékszám, adószám, TEÁOR, székhely, jogi státusz, évfordulók; bitemporális modell a hatályosság és lekérdezés idejéhez.
3. **Pénzügyi adatbázis**: beszámolók egységesítése; deviza, ezer Ft/Ft egység, időszak, konszolidált/egyedi jelleg, javított beszámolók, saját tőke, likviditás, adósság, árbevétel és létszám. Független visszaellenőrzés.
4. **Cégkapcsolati háló**: időbélyegzett jogi személyek, tulajdonosi és vezetői szerepek megfelelő jogalappal; forrás és bizonyosság minden élen; valódi tulajdonosi arányok, adatvédelmi korlátozások.
5. **Hazai hatósági integráció**: EKR exportok, Cégközlöny, GVH, NAV egyes adatbázisok és közpénzügyi adatforrások engedélyezett kapcsolatai. Időbeli változások, adatfrissítés és bizonyítékváltozás-figyelés.
6. **Nyilvános hosztolás**: hitelesített források, gyorsítótár, országos keresési index, rate limit, visszaélés elleni védelem, adatkorrekció és adatvédelmi folyamat, mobilbarát web, dokumentált API, semleges, magyarázható pénzügyi indikátorok. Nincs automatikus feketedobozos kockázatminősítés.
7. **Kiadási kapu**: független mintaellenőrzés kis- és nagyvállalatok, azonos nevű cégek, megszűnt cégek, hiányzó rekordok és téves találatok esetében; forrásonkénti lefedettségmérés. Csak igazolt funkcióknál állítható kiváltás.

## Fejlesztés

```sh
.venv/bin/python -m unittest discover -s tests -v
```

API: GET /health, GET /api/search?name=..., POST /api/check (JSON: name, tax_id, registration_number, since). A kiszolgáló csak loopback címen indul; nem production webszerver. A projekt MIT licencű. A nyilvános webszolgáltatás hosztolása külön kiadási lépés; a forráskód futtatható helyben.
