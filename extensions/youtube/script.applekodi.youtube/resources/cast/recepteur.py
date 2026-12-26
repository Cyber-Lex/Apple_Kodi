#!/usr/bin/env python3
"""Récepteur de cast YouTube pour Kodi (Apple Kodi TV), écrit sans dépendance.

- Découverte DIAL : SSDP (UDP 1900, multicast 239.255.255.250) + HTTP (port 8099, adresse du réseau local).
- Protocole « lounge » de YouTube : écran, jeton, liaison (bind), commandes, état.
  Depuis décembre 2026, la liaison exige le « screenIdSecret » délivré avec l'identifiant
  d'écran (generate_screen_id?enable_screen_id_secret_generation=true), sinon HTTP 403.
- Association par code TV (get_pairing_code), sur demande.
- Pont vers Kodi : JSON-RPC local (127.0.0.1:9090) ; lecture par l'addon YouTube.

Lancé et surveillé par le service de script.applekodi.youtube. N'affiche jamais de jeton.
"""
import http.client, http.server, ipaddress, json, os, random, re, socket, socketserver, ssl, string, sys, threading, time, urllib.parse, uuid
from xml.sax.saxutils import escape

PROFIL = os.environ.get("VFYT_PROFIL", ".")
NOM = os.environ.get("VFYT_NOM", "Apple Kodi TV")
PORT = int(os.environ.get("VFYT_PORT", "8099"))
DETAIL = os.environ.get("VFYT_DETAIL") == "1"
APP = "ytcr"
LECTURE = "plugin://plugin.video.youtube/play/?video_id={}"
UA = "Mozilla/5.0 (SMART-TV; Linux; Tizen 6.0) AppleWebKit/538.1 (KHTML, like Gecko) Version/6.0 TV Safari/538.1"
SSDP_GRP, SSDP_PORT = "239.255.255.250", 1900
DIAL_ST = "urn:dial-multiscreen-org:service:dial:1"

def dire(niveau, *m):
    sys.stdout.write(niveau + " " + " ".join(str(x) for x in m) + "\n"); sys.stdout.flush()
info = lambda *m: dire("INFO", *m)
erreur = lambda *m: dire("ERREUR", *m)
detail = lambda *m: DETAIL and dire("DETAIL", *m)

# ---------- persistance (identifiants stables, rien d'autre) ----------
FICHIER = os.path.join(PROFIL, "cast.json")
def charger():
    try:
        with open(FICHIER, encoding="utf8") as f: return json.load(f)
    except (OSError, ValueError): return {}
def sauver(d):
    os.makedirs(PROFIL, exist_ok=True)
    fd = os.open(FICHIER + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf8") as f: json.dump(d, f)
    os.replace(FICHIER + ".tmp", FICHIER)
ETAT = charger()
if not ETAT.get("uuid"): ETAT["uuid"] = str(uuid.uuid4())
if not ETAT.get("device_id"): ETAT["device_id"] = str(uuid.uuid4())
sauver(ETAT)

def ip_locale():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1", 9)); return s.getsockname()[0]          # aucun paquet envoyé
    finally: s.close()

def privee(ip):
    try: a = ipaddress.ip_address(ip); return a.is_private or a.is_loopback
    except ValueError: return False

# ---------- HTTPS en IPv4 ----------
CTX = ssl.create_default_context()
class Cnx(http.client.HTTPSConnection):
    def connect(self):
        ip = socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
        self.sock = CTX.wrap_socket(socket.create_connection((ip, self.port), self.timeout), server_hostname=self.host)

def https(methode, chemin, form=None, delai=20, flux=False):
    c = Cnx("www.youtube.com", 443, timeout=delai)
    h = {"User-Agent": UA, "Origin": "https://www.youtube.com"}
    corps = None
    if form is not None: corps = urllib.parse.urlencode(form).encode(); h["Content-Type"] = "application/x-www-form-urlencoded"
    c.request(methode, chemin, body=corps, headers=h)
    r = c.getresponse()
    if flux: return c, r
    t = r.read().decode("utf8", "replace"); c.close()
    return r.status, t

# ---------- Kodi (JSON-RPC TCP local, notifications comprises) ----------
class Kodi:
    def __init__(self, rappel):
        self.rappel, self.n, self.attente, self.verrou, self.s = rappel, 0, {}, threading.Lock(), None
        threading.Thread(target=self.boucle, daemon=True).start()
    def boucle(self):
        while True:
            try:
                s = socket.create_connection(("127.0.0.1", 9090), 5); s.settimeout(None); self.s = s
                tampon, prof, dans, echap, debut = "", 0, False, False, 0
                dec = __import__("codecs").getincrementaldecoder("utf8")()
                while True:
                    b = s.recv(65536)
                    if not b: break
                    tampon += dec.decode(b); i = 0
                    while i < len(tampon):
                        c = tampon[i]
                        if dans:
                            if echap: echap = False
                            elif c == "\\": echap = True
                            elif c == '"': dans = False
                        elif c == '"': dans = True
                        elif c == "{":
                            if prof == 0: debut = i
                            prof += 1
                        elif c == "}":
                            prof -= 1
                            if prof == 0:
                                try: self.message(json.loads(tampon[debut:i + 1]))
                                except ValueError: pass
                                tampon = tampon[i + 1:]; i = -1
                        i += 1
            except OSError: pass
            self.s = None
            for e in list(self.attente.values()): e["r"] = {"error": "déconnecté"}; e["ev"].set()
            time.sleep(2)
    def message(self, m):
        if "id" in m and m["id"] in self.attente:
            e = self.attente.pop(m["id"]); e["r"] = m; e["ev"].set()
        elif m.get("method"):
            try: self.rappel(m["method"], (m.get("params") or {}).get("data"))
            except Exception as x: erreur("événement Kodi", m["method"], repr(x))
    def appel(self, methode, params=None, delai=10):
        with self.verrou: self.n += 1; i = self.n
        e = {"ev": threading.Event(), "r": None}; self.attente[i] = e
        try:
            if not self.s: raise OSError("Kodi indisponible")
            self.s.sendall(json.dumps({"jsonrpc": "2.0", "id": i, "method": methode, "params": params or {}}).encode())
        except OSError as x: self.attente.pop(i, None); raise RuntimeError(str(x))
        if not e["ev"].wait(delai): self.attente.pop(i, None); raise RuntimeError("délai " + methode)
        if "error" in e["r"]: raise RuntimeError(f"{methode} : {e['r']['error']}")
        return e["r"].get("result")

sec = lambda t: t["hours"] * 3600 + t["minutes"] * 60 + t["seconds"] + t["milliseconds"] / 1000 if t else 0
def hms(s): s = max(0, int(s)); return {"hours": s // 3600, "minutes": s // 60 % 60, "seconds": s % 60, "milliseconds": 0}

# ---------- lounge ----------
class Lounge:
    BASE = "/api/lounge"
    def __init__(self):
        self.verrou_envoi = threading.Lock()
        self.rid, self.ofs, self.aid = 0, 0, 0
        self.sid = self.gsid = None
        self.jeton = None; self.jeton_fin = 0
        self.file, self.index, self.liste, self.ctt, self.params = [], 0, "", None, None
        self.cpn = self.nouveau_cpn()
        self.actif = False; self.lancement = False; self.lancement_t = 0
        self.telephones = {}
        self.kodi = Kodi(self.evenement_kodi)
        self.etat_cast = "stopped"
        self.ecran()

    # --- identité de l'écran ---
    def ecran(self):
        if ETAT.get("screen_id") and ETAT.get("screen_secret"): return
        st, t = https("GET", self.BASE + "/pairing/generate_screen_id?enable_screen_id_secret_generation=true")
        if st != 200: raise RuntimeError(f"generate_screen_id HTTP {st}")
        t = t.strip()
        if not t.startswith("{"): raise RuntimeError("generate_screen_id : pas de secret dans la réponse")
        j = json.loads(t); ETAT["screen_id"] = j["screenId"]; ETAT["screen_secret"] = j["screenIdSecret"]; sauver(ETAT)
        info("nouvel écran YouTube enregistré")

    def secret(self): return {"screenIdSecret": ETAT["screen_secret"], "enforce_screen_id_secret_validation": "true"}

    def jeton_lounge(self, forcer=False):
        if self.jeton and not forcer and time.time() < self.jeton_fin: return self.jeton
        st, t = https("POST", self.BASE + "/pairing/get_lounge_token_batch", {"screen_ids": ETAT["screen_id"]})
        if st != 200: raise RuntimeError(f"get_lounge_token_batch HTTP {st}")
        s = json.loads(t)["screens"][0]
        self.jeton = s["loungeToken"]; self.jeton_fin = time.time() + 6 * 3600       # renouvelé toutes les 6 h
        return self.jeton

    def zx(self): return "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    def nouveau_cpn(self): return "".join(random.choices(string.ascii_letters + string.digits + "-_", k=16))

    def base_params(self):
        p = {"device": "LOUNGE_SCREEN", "id": ETAT["device_id"], "name": NOM, "app": APP, "theme": "cl",
             "capabilities": "que,dsdtr,atp,mus", "mdx-version": "3", "loungeIdToken": self.jeton_lounge(),
             "VER": "8", "v": "2", "t": "1", "CVER": "1", "zx": self.zx()}
        p.update(self.secret()); return p

    def lier(self):
        """Ouvre une session (bind initial). Renvoie les messages reçus."""
        self.rid = random.randint(10000, 99999); self.ofs = 0; self.aid = 0
        p = self.base_params(); p["RID"] = str(self.rid)
        st, t = https("POST", self.BASE + "/bc/bind?" + urllib.parse.urlencode(p), {"count": "0"})
        if st == 401 or st == 403 and "secret" in t:
            info(f"liaison refusée (HTTP {st}) : nouvel écran"); ETAT.pop("screen_id", None); ETAT.pop("screen_secret", None); self.ecran(); self.jeton_lounge(True)
            p = self.base_params(); p["RID"] = str(self.rid)
            st, t = https("POST", self.BASE + "/bc/bind?" + urllib.parse.urlencode(p), {"count": "0"})
        if st != 200: raise RuntimeError(f"bind HTTP {st} : {t[:120]!r}")
        msgs = self.trames(t)
        for a, m in msgs:
            if m[0] == "c": self.sid = m[1]
            elif m[0] == "S": self.gsid = m[1]
        if not (self.sid and self.gsid): raise RuntimeError("bind : session absente de la réponse")
        info("liaison YouTube établie")
        return msgs

    @staticmethod
    def trames(texte):
        """Découpe « longueur\\n[...] » en messages [(aid, [commande, args])], par appariement des crochets."""
        res, i, n = [], 0, len(texte)
        while i < n:
            j = texte.find("[", i)
            if j < 0: break
            prof, dans, echap, k = 0, False, False, j
            while k < n:
                c = texte[k]
                if dans:
                    if echap: echap = False
                    elif c == "\\": echap = True
                    elif c == '"': dans = False
                elif c == '"': dans = True
                elif c == "[": prof += 1
                elif c == "]":
                    prof -= 1
                    if prof == 0: break
                k += 1
            if k >= n: break
            try:
                for a, m in json.loads(texte[j:k + 1]): res.append((a, m))
            except (ValueError, TypeError): pass
            i = k + 1
        return res

    def ecouter(self):
        """Long-poll : boucle de réception des commandes, avec reconnexion automatique."""
        attente = 1
        while True:
            try:
                if not self.sid: self.traiter(self.lier())
                p = self.base_params(); p.update({"RID": "rpc", "SID": self.sid, "gsessionid": self.gsid, "AID": str(self.aid), "CI": "0", "TYPE": "xmlhttp"})
                c, r = https("GET", self.BASE + "/bc/bind?" + urllib.parse.urlencode(p), delai=300, flux=True)
                if r.status != 200:
                    r.read(); c.close()
                    info(f"écoute : HTTP {r.status}, nouvelle liaison"); self.sid = None
                    if r.status in (401, 403): self.jeton_lounge(True)
                    time.sleep(attente); attente = min(attente * 2, 60); continue
                attente = 1; tampon = ""; dec = __import__("codecs").getincrementaldecoder("utf8")()
                while True:
                    b = r.read1(65536)
                    if not b: break
                    tampon += dec.decode(b)
                    # on traite les trames complètes, on garde le reste
                    fin = self.fin_trames(tampon)
                    if fin:
                        self.traiter(self.trames(tampon[:fin])); tampon = tampon[fin:]
                c.close()
            except (OSError, http.client.HTTPException, RuntimeError, ValueError) as x:
                erreur("écoute :", type(x).__name__, str(x)[:150]); self.sid = None
                time.sleep(attente); attente = min(attente * 2, 60)

    @staticmethod
    def fin_trames(t):
        """Position juste après la dernière trame complète du tampon (0 si aucune)."""
        dern, i, n = 0, 0, len(t)
        while i < n:
            j = t.find("[", i)
            if j < 0: break
            prof, dans, echap, k = 0, False, False, j
            while k < n:
                c = t[k]
                if dans:
                    if echap: echap = False
                    elif c == "\\": echap = True
                    elif c == '"': dans = False
                elif c == '"': dans = True
                elif c == "[": prof += 1
                elif c == "]":
                    prof -= 1
                    if prof == 0: break
                k += 1
            if k >= n: break
            dern = i = k + 1
        return dern

    def envoyer(self, *messages):
        """messages = (nom, {cle: valeur}) ; POST vers le bind de la session."""
        if not self.sid: return
        with self.verrou_envoi:
            self.rid += 1
            p = self.base_params(); p.update({"RID": str(self.rid), "SID": self.sid, "gsessionid": self.gsid, "AID": str(self.aid)})
            corps = {"count": str(len(messages)), "ofs": str(self.ofs)}
            for i, (nom, args) in enumerate(messages):
                corps[f"req{i}__sc"] = nom
                for k, v in (args or {}).items(): corps[f"req{i}_{k}"] = "" if v is None else str(v)
            try:
                st, t = https("POST", self.BASE + "/bc/bind?" + urllib.parse.urlencode(p), corps)
                if st == 200:
                    self.ofs += len(messages)
                    info("▶ iPhone :", " + ".join(f"{m[0]}(état {m[1].get('state', '-')}, {m[1].get('currentTime', '-')} s)" if m[1] and "state" in m[1] else m[0] for m in messages))
                else: erreur("envoi", ",".join(m[0] for m in messages), "HTTP", st); self.sid = None if st in (400, 404, 410) else self.sid
            except (OSError, http.client.HTTPException) as x: erreur("envoi :", str(x)[:120])

    # --- commandes reçues de l'iPhone ---
    def traiter(self, msgs):
        for a, m in msgs:
            if isinstance(a, int) and a > self.aid: self.aid = a
            if not m: continue
            cmd, args = m[0], (m[1] if len(m) > 1 and isinstance(m[1], dict) else {})
            if cmd in ("c", "S", "noop"): continue
            if cmd not in ("loungeStatus", "remoteConnected", "remoteDisconnected"):
                sur = {k: (v if k in ("videoId", "currentTime", "currentIndex", "newTime", "volume", "muted", "listId") else "…") for k, v in args.items() if k != "ctt"}
                if "videoIds" in args: sur["videoIds"] = f"{len(args['videoIds'].split(','))} vidéo(s)"
                info("◀ iPhone :", cmd, json.dumps(sur, ensure_ascii=False) if sur else "")
            try: self.commande(cmd, args)
            except Exception as x: erreur("commande", cmd, type(x).__name__, str(x)[:150])

    def commande(self, cmd, a):
        if cmd == "remoteConnected":
            self.telephones[a.get("id", "?")] = a.get("name", "?"); info("téléphone connecté :", a.get("name", "?"))
            threading.Thread(target=self.reveiller, daemon=True).start()
            self.envoyer(("onHasPreviousNextChanged", self.precsuiv()), self.msg_volume())
        elif cmd == "remoteDisconnected":
            self.telephones.pop(a.get("id", "?"), None); info("téléphone déconnecté :", a.get("name", "?"))
        elif cmd == "loungeStatus":
            try: d = [x for x in json.loads(a.get("devices", "[]")) if x.get("type") == "REMOTE_CONTROL"]
            except ValueError: d = []
            if d: info("téléphones liés :", ", ".join(x.get("name", "?") for x in d))
        elif cmd == "getNowPlaying": self.envoyer(self.msg_now())
        elif cmd == "getVolume": self.envoyer(self.msg_volume())
        elif cmd == "setPlaylist":
            self.file = [v for v in (a.get("videoIds") or a.get("videoId", "")).split(",") if v]
            self.liste, self.ctt, self.params = a.get("listId", ""), a.get("ctt"), a.get("params")
            vid = a.get("videoId") or (self.file[0] if self.file else None)
            try: self.index = int(a.get("currentIndex", self.file.index(vid) if vid in self.file else 0))
            except ValueError: self.index = 0
            if vid: self.jouer(vid, float(a.get("currentTime", 0) or 0))
        elif cmd == "updatePlaylist":
            if "videoIds" in a: self.file = [v for v in a["videoIds"].split(",") if v]
            if a.get("listId"): self.liste = a["listId"]
            cur = self.file[self.index] if 0 <= self.index < len(self.file) else None
            info("file d'attente :", len(self.file), "vidéo(s)")
            if cur is None and self.file: self.index = 0
            self.envoyer(("onHasPreviousNextChanged", self.precsuiv()))
        elif cmd == "play": self.vitesse(True)
        elif cmd == "pause": self.vitesse(False)
        elif cmd == "seekTo": self.aller(float(a.get("newTime", 0) or 0))
        elif cmd == "setVolume": self.volume(a)
        elif cmd == "next": self.sauter(1)
        elif cmd == "previous": self.sauter(-1)
        elif cmd == "stopVideo": self.arreter()
        elif cmd in ("getSubtitlesTrack", "setSubtitlesTrack", "setAutoplayMode", "dpadCommand", "onUserActivity", "getDiscoveryDeviceId"): pass
        else: detail("commande ignorée :", cmd)

    # --- état ---
    def precsuiv(self): return {"hasPrevious": str(self.index > 0).lower(), "hasNext": str(self.index < len(self.file) - 1).lower()}
    def joueur(self):
        try: l = self.kodi.appel("Player.GetActivePlayers")
        except RuntimeError: return None
        v = [p for p in l if p.get("type") == "video"]; return v[0]["playerid"] if v else None
    def proprietes(self):
        p = self.joueur()
        if p is None: return None
        r = self.kodi.appel("Player.GetProperties", {"playerid": p, "properties": ["time", "totaltime", "speed", "percentage"]})
        return sec(r["time"]), sec(r["totaltime"]), r["speed"]
    def etat_num(self, pr):
        if self.lancement: return 3
        if not self.actif or pr is None: return -1
        return 1 if pr[2] else 2
    def msg_etat(self):
        pr = self.proprietes() if self.actif else None
        t, d = (pr[0], pr[1]) if pr else (0, 0)
        return {"currentTime": round(t, 3), "state": self.etat_num(pr), "duration": round(d, 3), "cpn": self.cpn,
                "loadedTime": round(t, 3), "seekableStartTime": 0, "seekableEndTime": round(d, 3)}
    def msg_now(self):
        if not self.actif or not self.file: return ("nowPlaying", {})
        e = self.msg_etat(); e.update({"videoId": self.file[self.index], "listId": self.liste, "currentIndex": self.index})
        return ("nowPlaying", e)
    def msg_volume(self):
        try: r = self.kodi.appel("Application.GetProperties", {"properties": ["volume", "muted"]}); return ("onVolumeChanged", {"volume": r["volume"], "muted": str(r["muted"]).lower()})
        except RuntimeError: return ("onVolumeChanged", {"volume": 100, "muted": "false"})

    # --- réveil de l'addon YouTube ---
    def port_proxy(self):
        try:
            s = open(os.path.join(PROFIL, "..", "..", "plugin.video.youtube", "settings.xml"), encoding="utf8").read()
            i = s.find('id="kodion.http.port"'); return int(s[s.index(">", i) + 1:s.index("<", i)]) if i >= 0 else 50152
        except (OSError, ValueError): return 50152
    def proxy_pret(self):
        try:
            c = http.client.HTTPConnection("127.0.0.1", self.port_proxy(), timeout=1.5); c.request("GET", "/youtube/ping")
            ok = c.getresponse().status < 500; c.close(); return ok
        except OSError: return False
    def reveiller(self, attendre=False, ecran=True):
        """Le proxy local de l'addon YouTube s'endort après 30 s sans lecture ; son réveil coûtait 20 à 45 s au 1er cast.
        On le réveille par ses propres messages internes (ceux que l'addon s'envoie), dès qu'un téléphone se connecte."""
        t0 = time.time()
        try:
            if ecran: self.kodi.appel("Input.ExecuteAction", {"action": "noop"})        # sort Kodi de l'économiseur d'écran
            for cible in ("plugin_wakeup", "server_wakeup"):
                self.kodi.appel("JSONRPC.NotifyAll", {"sender": "plugin.video.youtube", "message": "service_ipc", "data": {"target": cible, "response_required": False}})
        except RuntimeError as x: erreur("réveil YouTube :", x); return False
        if not attendre: return True
        while time.time() - t0 < 10:
            if self.proxy_pret(): info(f"proxy YouTube prêt en {time.time() - t0:.1f} s"); return True
            time.sleep(.25)
        erreur("proxy YouTube toujours endormi après 10 s"); return False
    def garder_eveille(self):
        """Le proxy YouTube ne doit jamais s'endormir : dans l'addon YouTube 7.4.4, un réveil laisse parfois l'ancien socket
        ouvert sur le même port (allow_reuse_port) ; la moitié des connexions tombent alors dessus et expirent (20 à 45 s).
        Un message interne toutes les 20 s remet son compteur d'inactivité à zéro (sans toucher à l'économiseur d'écran)."""
        while True:
            time.sleep(20)
            if not self.lancement:
                try: self.reveiller(ecran=False)
                except Exception as x: erreur("garder éveillé", repr(x))

    # --- actions sur Kodi ---
    def jouer(self, vid, depuis=0.0):
        if not re.fullmatch(r"[\w-]{11}", vid or ""): erreur("identifiant vidéo refusé :", repr(vid)[:40]); return
        info("lecture :", vid, f"à {int(depuis)} s" if depuis > 5 else "")
        self.cpn = self.nouveau_cpn(); self.actif = True; self.lancement = True; self.lancement_t = time.time(); self.annuler = False
        if vid in self.file: self.index = self.file.index(vid)
        self.essai = 0; self.demarre = False; self.vid_cours = vid; self.depuis = depuis
        threading.Thread(target=self.ouvrir_kodi, daemon=True).start()            # Kodi d'abord, la réponse à l'iPhone ensuite
        self.envoyer(self.msg_now(), ("onHasPreviousNextChanged", self.precsuiv()))
    def ouvrir_kodi(self):
        vid, depuis = self.vid_cours, self.depuis
        opts = {"resume": hms(depuis)} if depuis > 5 else {}
        self.essai += 1; self.echec = False; t0 = time.time()
        if not self.proxy_pret(): info("proxy YouTube endormi : réveil avant lecture"); self.reveiller(attendre=True)
        info(f"→ Kodi : Player.Open {vid} (essai {self.essai})")
        try: r = self.kodi.appel("Player.Open", {"item": {"file": LECTURE.format(vid)}, "options": opts}, delai=45); info(f"← Kodi : {r} en {time.time() - t0:.1f} s")
        except RuntimeError as x: erreur("← Kodi : Player.Open", x); self.echec = True
        for _ in range(50):                                   # suivi du vrai démarrage (25 s max, puis nouvel essai)
            if self.vid_cours != vid or not self.lancement: return
            if self.demarre:
                pr = self.proprietes()
                if pr and pr[2]:
                    self.lancement = False; info(f"lecture démarrée en {time.time() - t0:.1f} s"); self.envoyer(self.msg_now(), ("onStateChange", self.msg_etat())); return
            if self.echec: break
            time.sleep(.5)
        if self.vid_cours != vid: return
        self.fermer_erreur_kodi()
        if self.essai < 2:
            info("échec du démarrage dans Kodi : nouvel essai"); time.sleep(1); return self.ouvrir_kodi()
        erreur("lecture impossible après 2 essais :", vid)
        self.lancement = False; self.actif = False; self.envoyer(("nowPlaying", {}), ("onStateChange", self.msg_etat()))
    def fermer_erreur_kodi(self):
        """Ferme le message « Échec de lecture » de Kodi s'il vient de notre lancement raté."""
        for _ in range(6):
            try:
                if self.kodi.appel("XBMC.GetInfoBooleans", {"booleans": ["Window.IsActive(okdialog)"]}).get("Window.IsActive(okdialog)"):
                    self.kodi.appel("Input.ExecuteAction", {"action": "close"}); info("message « Échec de lecture » de Kodi fermé"); return
            except RuntimeError: return
            time.sleep(.5)
    def vitesse(self, jouer):
        p = self.joueur()
        if p is None: return
        info(f"→ Kodi : {'reprise' if jouer else 'pause'}"); self.kodi.appel("Player.PlayPause", {"playerid": p, "play": jouer})
    def aller(self, t):
        p = self.joueur()
        if p is None: return
        info(f"→ Kodi : aller à {int(t)} s"); self.kodi.appel("Player.Seek", {"playerid": p, "value": {"time": hms(t)}})
    def volume(self, a):
        if os.path.exists(os.path.join(PROFIL, "test-son-coupe")):
            info("volume ignoré (verrou de test : son coupé)"); self.kodi.appel("Application.SetMute", {"mute": True}); return
        if "volume" in a and a["volume"] not in ("", None): self.kodi.appel("Application.SetVolume", {"volume": max(0, min(100, int(float(a["volume"]))))})
        if "muted" in a:
            muet = str(a["muted"]).lower() == "true"
            if not muet and os.path.exists(os.path.join(PROFIL, "test-son-coupe")): info("son laissé coupé (verrou de test)"); return
            self.kodi.appel("Application.SetMute", {"mute": muet})
    def sauter(self, sens):
        i = self.index + sens
        if 0 <= i < len(self.file): self.index = i; self.jouer(self.file[i])
    def arreter(self):
        if self.lancement: self.annuler = True; self.vid_cours = None; info("arrêt demandé pendant le chargement : la vidéo sera coupée dès son démarrage")
        self.lancement = False
        p = self.joueur()
        if p is not None and self.actif: info("→ Kodi : arrêt"); self.kodi.appel("Player.Stop", {"playerid": p})
        self.actif = False; self.envoyer(("nowPlaying", {}), ("onStateChange", self.msg_etat()))

    # --- événements de Kodi (télécommande de la TV, fin de vidéo, autre lecture) ---
    def evenement_kodi(self, m, d):
        if m == "Player.OnAVStart" and getattr(self, "annuler", False):
            self.annuler = False
            def couper():
                p = self.joueur()
                if p is not None: info("→ Kodi : arrêt (annulé depuis l'iPhone)"); self.kodi.appel("Player.Stop", {"playerid": p})
            threading.Thread(target=couper, daemon=True).start(); return
        if m == "Application.OnVolumeChanged":
            threading.Thread(target=lambda: self.envoyer(self.msg_volume()), daemon=True).start(); return
        if not self.actif: return
        if self.lancement:
            if m == "Player.OnAVStart": self.demarre = True; info("← Kodi : la vidéo démarre")
            elif m == "Player.OnStop": self.echec = True; info("← Kodi : arrêt pendant le lancement (échec d'ouverture)")
            return
        def tache():
            if m == "Player.OnPlay" and not self.lancement and time.time() - self.lancement_t > 8:
                self.actif = False; self.envoyer(("nowPlaying", {})); return                  # autre lecture lancée sur la TV
            if m in ("Player.OnPause", "Player.OnResume", "Player.OnSeek", "Player.OnSpeedChanged"): self.envoyer(("onStateChange", self.msg_etat()))
            if m == "Player.OnStop" and not self.lancement:
                if d and d.get("end"):
                    info("fin de la vidéo")
                    if self.index < len(self.file) - 1: self.sauter(1); return
                self.actif = False; self.envoyer(("nowPlaying", {}), ("onStateChange", self.msg_etat()))
        threading.Thread(target=tache, daemon=True).start()

    def tic(self):
        """État envoyé toutes les 10 s pendant une lecture (la barre de progression de l'iPhone reste juste)."""
        while True:
            time.sleep(10)
            if self.actif and not self.lancement and self.sid:
                try: self.envoyer(("onStateChange", self.msg_etat()))
                except Exception as x: erreur("tic", repr(x))

    # --- association ---
    def enregistrer_code(self, code):
        """Code envoyé par l'iPhone via DIAL (lancement de l'appli YouTube sur l'écran)."""
        f = {"access_type": "permanent", "app": APP, "pairing_code": code, "screen_id": ETAT["screen_id"], "screen_name": NOM, "device_id": ETAT["device_id"]}
        f.update(self.secret())
        threading.Thread(target=self.reveiller, daemon=True).start()
        st, t = https("POST", self.BASE + "/pairing/register_pairing_code", f)
        info("association DIAL :", "réussie" if st == 200 else f"HTTP {st}")
        return st == 200

    def code_tv(self):
        f = {"access_type": "permanent", "app": APP, "lounge_token": self.jeton_lounge(), "screen_id": ETAT["screen_id"], "screenId": ETAT["screen_id"],
             "screen_name": NOM, "device_id": ETAT["device_id"]}
        f.update(self.secret())
        st, t = https("POST", self.BASE + "/pairing/get_pairing_code?ctx=pair", f)
        if st != 200: raise RuntimeError(f"get_pairing_code HTTP {st}")
        return t.strip()

# ---------- DIAL : HTTP ----------
def fiche():
    return f"""<?xml version="1.0"?>
<root xmlns="urn:schemas-upnp-org:device-1-0"><specVersion><major>1</major><minor>0</minor></specVersion>
<device><deviceType>urn:dial-multiscreen-org:device:dial:1</deviceType><friendlyName>{escape(NOM)}</friendlyName>
<manufacturer>Apple Kodi TV</manufacturer><modelName>Kodi</modelName><UDN>uuid:{ETAT['uuid']}</UDN>
<serviceList><service><serviceType>urn:dial-multiscreen-org:service:dial:1</serviceType><serviceId>urn:dial-multiscreen-org:serviceId:dial</serviceId>
<SCPDURL>/scpd.xml</SCPDURL><controlURL>/control</controlURL><eventSubURL>/event</eventSubURL></service></serviceList></device></root>"""

class Dial(http.server.BaseHTTPRequestHandler):
    server_version = "APPLEKODI-DIAL/1.0"; protocol_version = "HTTP/1.1"; timeout = 15
    def log_message(self, *a): pass
    def envoyer(self, code, corps=b"", entetes=None, ctype="text/xml; charset=utf-8"):
        self.send_response(code)
        if corps: self.send_header("Content-Type", ctype)
        for k, v in (entetes or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(corps))); self.end_headers()
        if corps and self.command != "HEAD": self.wfile.write(corps)
    def refuse(self):
        """Réseau local seulement, et jamais depuis une page web : un site visité à la maison pourrait sinon associer son propre
        téléphone à la TV (requête intersite, ou nom de domaine détourné vers notre adresse)."""
        o = self.headers.get("Origin"); u = urllib.parse.urlsplit(o or ""); h = u.hostname or ""
        web = o is not None and (o == "null" or u.scheme in ("http", "file") or u.scheme == "https" and h != "youtube.com" and not h.endswith(".youtube.com"))
        if privee(self.client_address[0]) and not web and self.headers.get("Host", self.server.ip).split(":")[0] == self.server.ip: return False
        self.close_connection = True; self.envoyer(403); return True
    def do_GET(self):
        if self.refuse(): return
        hote = f"http://{self.server.ip}:{PORT}"
        p = self.path.split("?")[0]
        if p in ("/dd.xml", "/ssdp/device-desc.xml"):
            self.envoyer(200, fiche().encode(), {"Application-URL": hote + "/apps/"})
        elif p.rstrip("/") == "/apps/YouTube":
            r = LOUNGE.actif or bool(LOUNGE.telephones)
            x = (f'<?xml version="1.0" encoding="UTF-8"?><service xmlns="urn:dial-multiscreen-org:schemas:dial" dialVer="1.7"><name>YouTube</name>'
                 f'<options allowStop="true"/><state>{"running" if r else "stopped"}</state>'
                 + ('<link rel="run" href="run"/>' if r else "")
                 + f'<additionalData><screenId>{ETAT.get("screen_id", "")}</screenId><theme>cl</theme><deviceId>{ETAT["device_id"]}</deviceId></additionalData></service>')
            self.envoyer(200, x.encode())
        else: self.envoyer(404)
    def do_POST(self):
        if self.refuse(): return
        t = self.headers.get("Content-Length") or "0"; n = int(t) if re.fullmatch(r"[0-9]{1,4}", t) else -1      # une demande DIAL tient en quelques octets
        if n < 0: self.close_connection = True; self.envoyer(413); return
        corps = self.rfile.read(n).decode("utf8", "replace") if n else ""
        if self.path.split("?")[0].rstrip("/") == "/apps/YouTube":
            q = urllib.parse.parse_qs(corps)
            code = (q.get("pairingCode") or [""])[0]
            info("lancement DIAL demandé par", self.client_address[0], "| code d'association", "présent" if code else "absent")
            if code: threading.Thread(target=LOUNGE.enregistrer_code, args=(code,), daemon=True).start()
            self.envoyer(201, b"", {"Location": f"http://{self.server.ip}:{PORT}/apps/YouTube/run"})
        else: self.envoyer(404)
    def do_DELETE(self):
        if self.refuse(): return
        if self.path.split("?")[0].rstrip("/") == "/apps/YouTube/run":
            info("arrêt DIAL demandé"); threading.Thread(target=LOUNGE.arreter, daemon=True).start(); self.envoyer(200)
        else: self.envoyer(404)
    do_HEAD = do_GET

class Serveur(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True

# ---------- DIAL : SSDP ----------
def ssdp(ip):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("", SSDP_PORT))
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton(SSDP_GRP) + socket.inet_aton(ip))
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    out.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip)); out.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    loc = f"http://{ip}:{PORT}/dd.xml"; usn = f"uuid:{ETAT['uuid']}"
    def annonce():
        while True:
            for nt, u in (("upnp:rootdevice", usn + "::upnp:rootdevice"), (DIAL_ST, usn + "::" + DIAL_ST), (usn, usn)):
                m = (f"NOTIFY * HTTP/1.1\r\nHOST: {SSDP_GRP}:{SSDP_PORT}\r\nCACHE-CONTROL: max-age=1800\r\nLOCATION: {loc}\r\nNT: {nt}\r\nNTS: ssdp:alive\r\n"
                     f"SERVER: Linux/6 UPnP/1.0 APPLEKODI/1.0\r\nUSN: {u}\r\nBOOTID.UPNP.ORG: 1\r\nCONFIGID.UPNP.ORG: 1\r\n\r\n")
                try: out.sendto(m.encode(), (SSDP_GRP, SSDP_PORT))
                except OSError: pass
            time.sleep(60)
    threading.Thread(target=annonce, daemon=True).start()
    while True:
        try: d, adr = s.recvfrom(4096)
        except OSError: continue
        if not privee(adr[0]): continue
        t = d.decode("utf8", "replace")
        if not t.startswith("M-SEARCH"): continue
        st = next((l.split(":", 1)[1].strip() for l in t.split("\r\n") if l.upper().startswith("ST:")), "")
        if st not in (DIAL_ST, "ssdp:all", "upnp:rootdevice"): continue
        rep_st = DIAL_ST if st == "ssdp:all" else st
        r = (f"HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=1800\r\nDATE: {time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())}\r\nEXT:\r\nLOCATION: {loc}\r\n"
             f"SERVER: Linux/6 UPnP/1.0 APPLEKODI/1.0\r\nST: {rep_st}\r\nUSN: {usn}::{rep_st}\r\nBOOTID.UPNP.ORG: 1\r\nCONFIGID.UPNP.ORG: 1\r\n\r\n")
        detail("SSDP : réponse à", adr[0], "pour", st)
        try: out.sendto(r.encode(), adr)
        except OSError: pass

# ---------- demande de code TV (fichier posé par Kodi) ----------
def surveiller_code():
    dem, fic = os.path.join(PROFIL, "code-demande"), os.path.join(PROFIL, "code.txt")
    jusqu = 0; prochain = 0
    while True:
        time.sleep(1)
        if os.path.exists(dem):
            try: os.remove(dem)
            except OSError: pass
            jusqu = time.time() + 600; prochain = 0
        if jusqu and time.time() < jusqu and time.time() >= prochain:
            try:
                c = LOUNGE.code_tv()
                with open(fic + ".tmp", "w") as f: f.write(c)
                os.replace(fic + ".tmp", fic); info("code TV prêt"); prochain = time.time() + 290
            except Exception as x: erreur("code TV :", x); prochain = time.time() + 30
        elif jusqu and time.time() >= jusqu:
            jusqu = 0
            try: os.remove(fic)
            except OSError: pass

def suivre_parent(parent):
    """Kodi arrêté brutalement : le récepteur s'arrête aussi (sinon il garde le port et bloque le suivant)."""
    while os.getppid() == parent: time.sleep(2)
    os._exit(0)

if __name__ == "__main__":
    threading.Thread(target=suivre_parent, args=(os.getppid(),), daemon=True).start()
    ip = ip_locale()
    if not privee(ip): erreur("adresse locale inattendue, arrêt"); sys.exit(2)
    LOUNGE = Lounge()
    srv = Serveur((ip, PORT), Dial); srv.ip = ip
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=ssdp, args=(ip,), daemon=True).start()
    threading.Thread(target=surveiller_code, daemon=True).start()
    threading.Thread(target=LOUNGE.tic, daemon=True).start()
    threading.Thread(target=LOUNGE.garder_eveille, daemon=True).start()
    info(f"récepteur « {NOM} » prêt sur {ip}:{PORT}")
    try: LOUNGE.ecouter()
    except KeyboardInterrupt: pass
