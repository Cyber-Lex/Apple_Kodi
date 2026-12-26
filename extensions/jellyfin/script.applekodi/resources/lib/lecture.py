"""Lecture par le lecteur natif de Kodi, avec synchronisation Jellyfin."""
import json, os, re, threading, time, urllib.request
import xbmc, xbmcaddon, xbmcgui, xbmcvfs
from .api import CHEMIN, Erreur, journal
from .commandes import Commandes

class Lecteur(xbmc.Player):
    def __init__(self, api, apres):
        super().__init__(); self.api, self.apres = api, apres; self.item = None; self.dernier = None; self.session = {}; self.pos = 0; self.v = threading.Lock(); self.osd = None
        self.source, self.converti, self.debit, self.audio, self.sous, self.en_pause, self.demarre, self.segments, self.suivant, self.vu = {}, False, 120, None, None, False, False, [], None, False
        self.t_play, self.suivi = 0, None
    def profil(self, debit):
        a = xbmcaddon.Addon("script.applekodi"); d = debit * 1000000; v = "h264,hevc,mpeg2video,mpeg4,vc1,vp8,vp9" + ("" if a.getSettingBool("convertir_av1") else ",av1")
        return d, {"Name": "Kodi", "MaxStreamingBitrate": d, "MaxStaticBitrate": d, "DirectPlayProfiles": [{"Type": "Video", "VideoCodec": v}, {"Type": "Audio"}],
            "TranscodingProfiles": [{"Type": "Video", "Container": "ts", "Protocol": "hls", "VideoCodec": "h264", "AudioCodec": "aac,ac3,eac3", "MaxAudioChannels": "6", "Context": "Streaming", "BreakOnNonKeyFrames": True}],
            "CodecProfiles": [], "SubtitleProfiles": [{"Format": f, "Method": m} for f in ("srt", "ass", "ssa", "sub", "vtt", "pgssub", "dvdsub", "subrip") for m in ("Embed", "External")]}
    def en_cours(self, i):
        return bool(self.item and self.isPlayingVideo() and i["Id"] in (self.item["Id"], self.item.get("SeriesId")))
    def lire(self, i, debut=False, **k):
        if not k and not debut and self.en_cours(i): xbmc.executebuiltin("ActivateWindow(fullscreenvideo)"); return
        try: self._lire(i, debut, **k)
        except Exception as e:
            self.demarre = False
            if isinstance(e, Erreur): journal(f"lecture impossible : {e}", xbmc.LOGERROR)
            else: import traceback; journal(traceback.format_exc(), xbmc.LOGERROR)
            xbmcgui.Dialog().notification("Jellyfin", "Lecture impossible", xbmcgui.NOTIFICATION_ERROR)
    def _lire(self, i, debut, pos=None, debit=None, audio=None, sous=None):
        api = self.api
        if i["Type"] == "Series":
            l = (api.appel("/Shows/NextUp", userId=api.uid, seriesId=i["Id"], limit=1, enableResumable="true") or {}).get("Items") or (api.appel(f"/Shows/{i['Id']}/Episodes", userId=api.uid, limit=1) or {}).get("Items")
            if not l: raise Erreur(404, "aucun épisode")
            i = l[0]
        elif i["Type"] == "BoxSet":
            l = (api.appel("/Items", userId=api.uid, parentId=i["Id"], sortBy="PremiereDate") or {}).get("Items") or []
            if not l: raise Erreur(404, "collection vide")
            i = next((x for x in l if not (x.get("UserData") or {}).get("Played")), l[0])
        i = api.appel(f"/Items/{i['Id']}", userId=api.uid)
        if pos is None: pos = 0 if debut else (i.get("UserData") or {}).get("PlaybackPositionTicks") or 0
        choisi = debit or xbmcaddon.Addon("script.applekodi").getSettingInt("debit"); debit, prof = self.profil(choisi)
        corps = {"UserId": api.uid, "DeviceProfile": prof, "StartTimeTicks": int(pos), "MaxStreamingBitrate": debit, "AutoOpenLiveStream": True, "EnableDirectPlay": True, "EnableDirectStream": True}
        if audio is not None: corps["AudioStreamIndex"] = audio
        if sous is not None: corps["SubtitleStreamIndex"] = sous
        r = api.appel(f"/Items/{i['Id']}/PlaybackInfo", corps, delai=40) or {}
        if not r.get("MediaSources"): raise Erreur(404, r.get("ErrorCode") or "aucune source")
        s = r["MediaSources"][0]; conv = bool(not (s.get("SupportsDirectPlay") or s.get("SupportsDirectStream")) and s.get("TranscodingUrl"))
        url = api.base + s["TranscodingUrl"] if conv else f"{api.base}/Videos/{i['Id']}/stream?static=true&mediaSourceId={s['Id']}&playSessionId={r.get('PlaySessionId','')}|X-Emby-Token={api.jeton}"
        li = xbmcgui.ListItem(i["Name"], path=url, offscreen=True); t = li.getVideoInfoTag(); t.setTitle(i["Name"]); t.setPlot(i.get("Overview") or ""); t.setYear(i.get("ProductionYear") or 0); t.setDuration(int((i.get("RunTimeTicks") or 0) / 1e7))
        if i["Type"] == "Episode": t.setMediaType("episode"); t.setTvShowTitle(i.get("SeriesName") or ""); t.setSeason(i.get("ParentIndexNumber") or 0); t.setEpisode(i.get("IndexNumber") or 0)
        else: t.setMediaType("movie")
        li.setArt({"poster": api.affiche(i), "fanart": api.fond(i), "clearlogo": api.logo(i)}); li.setContentLookup(False)
        if conv: li.setMimeType("application/vnd.apple.mpegurl")
        if pos: li.setProperty("StartOffset", str(pos / 1e7))
        meme = bool(self.item and self.item["Id"] == i["Id"])
        if self.item: self.finir(remplace=True)
        self.demarre = True; self.en_pause = False; self.source, self.converti, self.debit, self.audio, self.sous = s, conv, choisi, audio, sous
        if not meme: self.segments, self.suivant = [], None
        self.item = i; self.dernier = i["Id"]; self.pos = pos; self.session = {"ItemId": i["Id"], "MediaSourceId": s["Id"], "PlaySessionId": r.get("PlaySessionId"), "PlayMethod": "Transcode" if conv else "DirectPlay", "CanSeek": True}
        journal(f"lecture {self.session['PlayMethod']} à {pos/1e7:.0f} s"); self.t_play = time.time(); self.play(url, li); m = xbmc.Monitor(); vide = 0
        while self.demarre and self.item is i and vide < 40 and not m.waitForAbort(.5): vide = 0 if self.isPlaying() else vide + 1      # démarrage abandonné
        if self.demarre and self.item is i: self.demarre = False; self.finir()
    # --- synchronisation ---
    def envoyer(self, quoi, session=None, pos=None, **k):
        try: self.api.appel("/Sessions/Playing" + quoi, dict(session or self.session, PositionTicks=int(self.pos if pos is None else pos), **k), delai=8)
        except Erreur as e: journal(f"synchronisation : {e}")
    def releve(self):
        try: self.pos = self.getTime() * 1e7
        except RuntimeError: pass
    def position(self): self.releve(); return self.pos / 1e7
    def duree(self): return ((self.item or {}).get("RunTimeTicks") or 0) / 1e7
    def a_nous(self):
        """Le flux en cours est-il celui d'Apple Kodi TV ? (un cast ou une autre lecture peut l'avoir remplacé)"""
        if not self.item: return False
        try: f = self.getPlayingFile()
        except RuntimeError: return False
        return self.item["Id"].lower() in f.lower()
    def onAVStarted(self):
        if not self.item: return
        if not self.a_nous():                                    # une autre lecture a remplacé la nôtre
            if not self.demarre: journal("lecture remplacée par un autre média"); self.finir()
            return
        if self.suivi is self.item: return                       # déjà suivi (changement de piste, reprise du flux)
        self.demarre = False; i = self.item; self.suivi = i; threading.Thread(target=self.suivre, args=(i,), daemon=True).start(); threading.Thread(target=self.surcouche, args=(i,), daemon=True).start()
    def surcouche(self, i):
        for k in range(90):
            if xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)"): break
            if k == 50: xbmc.executebuiltin("ActivateWindow(fullscreenvideo)")
            xbmc.sleep(50)
        if self.item is not i or self.osd: return
        try: o = Commandes("script-applekodi-lecteur.xml", CHEMIN, "Default", "1080i").preparer(self); self.osd = o; o.doModal()
        except Exception as e: journal(f"commandes indisponibles : {e}", xbmc.LOGERROR)
        if self.osd is o: self.osd = None
        del o
    def suivre(self, i):
        m = xbmc.Monitor(); self.envoyer(""); n = 0
        if self.sous is not None: threading.Thread(target=self.appliquer_sous, args=(self.sous,), daemon=True).start()
        if self.audio is not None and not self.converti: self.appliquer_audio(self.audio)
        self.reperes(i)
        hors = perdu = 0
        while self.item is i and not m.waitForAbort(1):
            if not self.isPlayingVideo() or not self.a_nous():
                if self.item is i: journal("lecture arrêtée ou remplacée"); self.finir()
                break
            if xbmc.getCondVisibility("Window.IsActive(fullscreenvideo)"):
                hors = 0
                if self.osd and not xbmc.getCondVisibility("Window.IsVisible(script-applekodi-lecteur.xml)"):
                    perdu += 1
                    if perdu >= 2: o, self.osd = self.osd, None; journal("commandes fermées de l'extérieur : réouverture"); o.fermer()
                else: perdu = 0
                if not self.osd and n % 2 == 0: threading.Thread(target=self.surcouche, args=(i,), daemon=True).start()
            else:
                hors += 1
                if hors >= 3: journal("plein écran quitté : arrêt de la lecture"); self.stop(); break
            self.releve(); n += 1
            if self.osd and self.segments: self.osd.reperer(self.pos / 1e7)
            if n % 10 == 0: self.envoyer("/Progress", IsPaused=self.en_pause)
        if self.suivi is i: self.suivi = None
        if m.abortRequested() and self.osd: self.osd.fermer()
    def reperes(self, i):
        """Une seule fois par titre : repères du serveur et épisode suivant."""
        if not self.segments:
            try: g = (self.api.sf(f"Items/{i['Id']}/Segments") or {}).get("segments") or {}
            except Erreur: g = {}
            if isinstance(g, list): g = {x.get("kind"): x for x in g}
            s = [("credits" if k == "outro" else k, float(v["startSeconds"]), float(v["endSeconds"])) for k, v in g.items() if k in ("intro", "recap", "credits", "outro") and v.get("endSeconds", 0) > v.get("startSeconds", 0)]
            if i["Type"] == "Episode":
                try: l = (self.api.appel(f"/Shows/{i['SeriesId']}/Episodes", userId=self.api.uid, startItemId=i["Id"], limit=2) or {}).get("Items") or []
                except Erreur: l = []
                self.suivant = next((x for x in l if x["Id"] != i["Id"] and x.get("LocationType") != "Virtual"), None)
                if self.suivant and not any(x[0] == "credits" for x in s): s.append(("credits", self.duree() - 30, self.duree()))
            self.segments = s
        if self.osd and self.suivant: self.osd.p("a_suivre", 1)
    def onPlayBackPaused(self):
        self.en_pause = True
        if self.item: self.releve(); threading.Thread(target=self.envoyer, args=("/Progress",), kwargs={"IsPaused": True}, daemon=True).start()
        if self.osd: self.osd.montrer()
    def onPlayBackResumed(self):
        self.en_pause = False
        if self.item: threading.Thread(target=self.envoyer, args=("/Progress",), kwargs={"IsPaused": False}, daemon=True).start()
        if self.osd and self.osd.mode: self.osd.montrer()
    def onPlayBackSeek(self, t, o): self.pos = t * 1e4
    def onPlayBackStopped(self):
        if not self.demarre: self.finir()
        elif time.time() - self.t_play > 1.5 and not self.isPlaying(): journal("démarrage annulé"); self.demarre = False; self.finir()     # avant : arrêt de l'ancien flux remplacé
    def onPlayBackEnded(self):
        if self.demarre: return
        if self.item: self.pos = self.item.get("RunTimeTicks") or self.pos
        self.finir()
    def onPlayBackError(self): self.demarre = False; self.finir(); xbmcgui.Dialog().notification("Jellyfin", "Lecture impossible", xbmcgui.NOTIFICATION_ERROR)
    def finir(self, remplace=False):
        with self.v:
            if not self.item: return
            s, p = self.session, (self.item.get("RunTimeTicks") or self.pos) if self.vu else self.pos; self.item = None; self.vu = False
        if self.osd: self.osd.fermer()
        self.envoyer("/Stopped", s, p)
        if not remplace: self.apres()
    # --- commandes ---
    def quitter(self): self.releve(); self.stop()
    def aller(self, s):
        try: self.seekTime(max(0, s)); self.pos = s * 1e7
        except RuntimeError: pass
    def terminer(self):
        """Fin du générique de fin : le titre compte comme vu."""
        with self.v: self.pos = (self.item or {}).get("RunTimeTicks") or self.pos; p = self.pos
        self.aller(p / 1e7 - 1)
    def passer_au_suivant(self):
        if not self.suivant: return
        if self.osd and self.osd.segment and self.osd.segment[0] == "credits": self.vu = True
        self.lire(self.suivant, debut=False, pos=None, debit=self.debit)
    def relancer(self, **k): self.releve(); self.lire(self.item, **dict({"pos": self.pos, "debit": self.debit, "audio": self.audio, "sous": self.sous}, **k))
    def choisir_debit(self, d):
        if d != self.debit: self.relancer(debit=d)
    def pistes(self, t): return [m for m in self.source.get("MediaStreams") or [] if m["Type"] == t]
    def etat(self):
        try: return json.loads(xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "Player.GetProperties", "params": {"playerid": 1, "properties": ["currentaudiostream", "currentsubtitle", "subtitleenabled"]}})))["result"]
        except (KeyError, ValueError): return {}
    def liste_audio(self):
        l = self.pistes("Audio"); c = self.audio
        if c is None: k = 0 if self.converti else (self.etat().get("currentaudiostream") or {}).get("index", 0); c = self.source.get("DefaultAudioStreamIndex") if self.converti else (l[k]["Index"] if k < len(l) else None)
        return [(m.get("DisplayTitle") or m.get("Language") or "Piste", m["Index"], m["Index"] == c) for m in l]
    def liste_sous(self):
        l = self.pistes("Subtitle"); e = self.etat(); c = self.sous
        if c is None:
            k = (e.get("currentsubtitle") or {}).get("index", -1) if e.get("subtitleenabled") and not self.converti else -1; i = [m for m in l if not m.get("IsExternal")]; c = i[k]["Index"] if 0 <= k < len(i) else -1
        return [("Désactivés", -1, c == -1)] + [(m.get("DisplayTitle") or m.get("Language") or "Piste", m["Index"], m["Index"] == c) for m in l] if l else []
    def liste_episodes(self):
        try: l = (self.api.appel(f"/Shows/{self.item['SeriesId']}/Episodes", userId=self.api.uid, seasonId=self.item.get("SeasonId")) or {}).get("Items") or []
        except Erreur: l = []
        return [(f"{x.get('IndexNumber') or ''}. {x['Name']}", x, x["Id"] == self.item["Id"]) for x in l if x.get("LocationType") != "Virtual"]
    def choisir_audio(self, idx):
        self.audio = idx
        if self.converti: self.relancer()
        else: self.appliquer_audio(idx)
    def appliquer_audio(self, idx):
        k = next((n for n, m in enumerate(self.pistes("Audio")) if m["Index"] == idx), None)
        if k is not None: self.setAudioStream(k)
    def choisir_sous(self, idx):
        self.sous = idx
        if idx >= 0 and self.converti and not self.adresse_sous(idx): self.relancer()      # sous-titres à incruster par le serveur
        else: self.appliquer_sous(idx)
    def adresse_sous(self, idx):
        u = next((m.get("DeliveryUrl") for m in self.pistes("Subtitle") if m["Index"] == idx and m.get("DeliveryMethod") == "External"), None)
        return u and (self.api.base + u if u.startswith("/") else u if u.startswith(("http://", "https://")) else None)      # jamais file://
    def rapatrier_sous(self, u, idx, m):
        """Télécharge à part : donnée directement à Kodi, l'adresse fige la vidéo pendant l'extraction par le serveur."""
        i = self.item; ext = {"subrip": "srt", "pgssub": "sup"}.get(m.get("Codec"), m.get("Codec") or "srt"); d = os.path.join(xbmcvfs.translatePath("special://temp/"), "applekodi"); f = os.path.join(d, re.sub(r"[^\w.-]", "", f"{self.source.get('Id')}-{idx}.{ext}"))      # noms donnés par le serveur : pas de « / »
        try:
            if not os.path.exists(f):
                os.makedirs(d, exist_ok=True)
                for x in os.listdir(d): os.remove(os.path.join(d, x))
                with urllib.request.urlopen(u, timeout=120) as r: c = r.read()
                with open(f, "wb") as h: h.write(c)
        except (OSError, ValueError) as e: journal(f"sous-titres indisponibles : {getattr(e, 'code', type(e).__name__)}"); xbmcgui.Dialog().notification("Jellyfin", "Sous-titres indisponibles", xbmcgui.NOTIFICATION_WARNING, 3000, False); return None
        return f if self.item is i and self.sous == idx else None
    def appliquer_sous(self, idx):
        if idx < 0: self.showSubtitles(False); return
        m = next((x for x in self.pistes("Subtitle") if x["Index"] == idx), {}); u = self.adresse_sous(idx)
        if u and (self.converti or m.get("IsExternal")):
            f = self.rapatrier_sous(u, idx, m)
            if not f: return
            self.setSubtitles(f)
        elif not self.converti: self.setSubtitleStream([x["Index"] for x in self.pistes("Subtitle") if not x.get("IsExternal")].index(idx))
        self.showSubtitles(True)
