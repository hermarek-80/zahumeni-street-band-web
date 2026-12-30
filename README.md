# Záhumení Street Band, web

Statický web. Obsah je ve složce `obsah/`, úvodní stránka v `sablony/uvod.html`, vzhled ve `styl.css`. Všechny stránky sestaví `python3 build.py`.

- **Nový koncert:** přidat záznam do `obsah/koncerty.json` a spustit `python3 build.py`. Po datu akce se termín sám přesune do archivu.
- **Skladba, člen, album:** `obsah/repertoar.json`, `obsah/clenove.json`, `obsah/alba.json`.
- **Ostrý web:** `python3 build.py --ostre` povolí vyhledávače. Náhled na GitHubu má `noindex`.
- **Při nasazení na zahumenistreetband.cz musí na hostingu zůstat složka `wp-content/uploads`**, vedou do ní fotky z starších alb. Přesměrování starých adres je v `.htaccess`.
- **Nové nebo vyměněné fotky:** po přidání JPG spustit `python3 fotky.py` (připraví úsporné WebP, potřebuje Pillow) a pak `python3 build.py`.
