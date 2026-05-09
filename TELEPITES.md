# 🤖 Discord Shop Ticket Bot – Teljes Telepítési Útmutató

---

## 1. lépés – Discord Bot létrehozása

1. Nyisd meg: https://discord.com/developers/applications
2. Kattints **"New Application"** → adj neki nevet (pl. `ShopBot`)
3. Bal oldalt kattints **"Bot"** → **"Add Bot"**
4. Kattints **"Reset Token"** → másold ki a tokent → **ezt sehova ne tedd ki!**
5. Ugyanitt kapcsold BE:
   - ✅ **SERVER MEMBERS INTENT**
   - ✅ **MESSAGE CONTENT INTENT**
   - ✅ **PRESENCE INTENT**
6. Bal oldalt **"OAuth2"** → **"URL Generator"**
   - Scopes: ✅ `bot` ✅ `applications.commands`
   - Bot Permissions:
     - ✅ Manage Channels
     - ✅ Send Messages
     - ✅ Read Message History
     - ✅ Embed Links
     - ✅ Manage Messages
     - ✅ View Channels
     - ✅ Use Slash Commands
7. Másold ki a generált URL-t → nyisd meg böngészőben → add hozzá a szerverhez

---

## 2. lépés – Eladók User ID-jának megkeresése

1. Discord-ban menj **Beállítások → Fejlett → Fejlesztői mód → BE**
2. Kattints jobb gombbal **@almos** nevére → **"Copy User ID"**
3. Kattints jobb gombbal **@karaj** nevére → **"Copy User ID"**
4. Nyisd meg a `bot.py` fájlt, és töltsd ki:

```python
SELLER_ALMOS_ID = 123456789012345678   # @almos ID-ja
SELLER_KARAJ_ID = 987654321098765432   # @karaj ID-ja
```

---

## 3. lépés – Railway.app (ingyenes 24/7 hosting)

### Regisztráció és feltöltés:

1. Menj: https://railway.app → **"Start a New Project"**
2. Regisztrálj **GitHub fiókkal** (szükséges)
3. Hozz létre egy új **GitHub repository**-t (pl. `discord-shop-bot`)
4. Töltsd fel a következő 4 fájlt a repo-ba:
   - `bot.py`
   - `requirements.txt`
   - `Procfile`
   - `railway.json`
5. Railway-en: **"New Project"** → **"Deploy from GitHub repo"** → válaszd ki a repo-t
6. Kattints a projektre → **"Variables"** fülre → **"New Variable"**:
   ```
   Name:  DISCORD_TOKEN
   Value: (ide illeszd a 2. lépésben kimásolt bot tokent)
   ```
7. Kattints **"Deploy"** → várj 1-2 percet amíg elindul

### Ellenőrzés:
- A **"Logs"** fülön látnod kell: `✅  Bot online: ShopBot (ID: ...)`

---

## 4. lépés – Bot beállítása a szerveren

Miután a bot online van, Discord-ban a **saját szerveredre** menj, és írd be bármely csatornába:

```
!setup
```

Ez kiküldi a shop üzenetet a **buy-here** csatornába a legördülő menüvel.

> ⚠️ **!setup csak egyszer kell** – újrafuttatáskor törli a régi üzenetet és újat küld.

---

## 5. lépés – Make.com integráció (Sikeres tranzakciók → Google Sheets)

### Mit kell tudni:
A bot minden sikeres tranzakciókor egy ilyen sort ír a log csatornába:

```
`ACTION:SUCCESSFUL_TRANSACTION | TIME:2024-01-15 14:32:11 UTC | ACTOR:moderator_neve | CHANNEL:done-ticket-vevo-paradicsom | CHANNEL_ID:1234567890 | PRODUCT:🍅 Paradicsom | BUYER:vevo_neve | BUYER_ID:9876543210`
```

### Make.com beállítás:

**1. Modul: Discord – Watch Messages**
- Connection: Discord bot token
- Channel ID: `1501241955655352430` (a log csatornád)
- Trigger: új üzenet

**2. Modul: Filter (csak sikeres tranzakció)**
- Condition: `{{1.content}}` **contains** `ACTION:SUCCESSFUL_TRANSACTION`

**3. Modul: Text Parser – Parse text**
- Text: `{{1.content}}`
- Pattern: `PRODUCT:([^|` + "`" + `]+)`  → kinyeri a terméknevet
- Pattern: `BUYER:([^|` + "`" + `]+)`    → kinyeri a vevő nevét
- Pattern: `TIME:([^|` + "`" + `]+)`     → kinyeri az időpontot
- Pattern: `ACTOR:([^|` + "`" + `]+)`    → kinyeri a moderátor nevét

**4. Modul: Google Sheets – Add a Row**
- Spreadsheet: a te Sheets fájlod
- Sheet: pl. "Tranzakciók"
- Oszlopok:
  | Oszlop | Érték |
  |--------|-------|
  | A (Dátum) | `{{3.group[3]}}` (TIME mező) |
  | B (Termék) | `{{3.group[1]}}` (PRODUCT mező) |
  | C (Vevő) | `{{3.group[2]}}` (BUYER mező) |
  | D (Moderátor) | `{{3.group[4]}}` (ACTOR mező) |

---

## 6. lépés – Google Sheets előkészítése

Hozz létre egy Sheets fájlt ezzel a fejléccel (1. sor):

| A | B | C | D |
|---|---|---|---|
| Dátum | Termék | Vevő | Moderátor |

---

## Összefoglalás – Mire van szükséged tőlem:

| Mit kell megadnod | Hol kell beírni |
|---|---|
| @almos Discord User ID | `bot.py` → `SELLER_ALMOS_ID` |
| @karaj Discord User ID | `bot.py` → `SELLER_KARAJ_ID` |
| Bot Token (Discord Dev Portal) | Railway → Variables → `DISCORD_TOKEN` |

---

## Ticket működése (összefoglaló)

```
Vásárló megnyitja #buy-here
        ↓
Legördülő menüből választ terméket
        ↓
Bot létrehoz privát #ticket-xxxx csatornát
  - Vásárló + moderátorok látják
  - Eladók (@almos @karaj) megjelennek mention-ként
        ↓
Moderátor rákattint "Magamra veszem" gombra
        ↓
         ├─ "Lezárás (nincs tranzakció)" → Log: CLOSED_NO_TRANSACTION
         └─ "Sikeres tranzakció + Lezárás" → Log: SUCCESSFUL_TRANSACTION
                                              ↓
                                         Make.com elkapja
                                              ↓
                                         Google Sheets sor
        ↓
Lezárt ticket-en: "Újra nyitás" vagy "Törlés"
```

---

## Hibaelhárítás

| Hiba | Megoldás |
|------|----------|
| Bot nem válaszol | Ellenőrizd Railway Logs-t, és hogy a TOKEN helyes-e |
| `!setup` nem működik | Bizonyosodj meg, hogy admin jogod van |
| Eladók nem jelennek meg | Töltsd ki `SELLER_ALMOS_ID` és `SELLER_KARAJ_ID` értékeit |
| Ticket nem nyílik | Bot-nak kell "Manage Channels" jog a szerveren |
| Make.com nem érzékeli | Ellenőrizd a log csatorna ID-t és a filter feltételt |
