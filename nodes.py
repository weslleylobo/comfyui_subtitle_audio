import os
import re
import torch
import subprocess
import tempfile
import numpy as np
import wave
import folder_paths

class ReadSRTSubtitles:
    """
    Lê um SRT (texto ou arquivo) e retorna listas alinhadas:
    - text[]
    - duration[] (end-start)
    - start[]
    - end[]

    Suporta juntar legendas em blocos (join_n) mantendo a timeline:
    - start = start do primeiro item do bloco
    - end = end do último item do bloco
    - duration = end - start
    """

    _time_re = re.compile(r"^(?P<h>\d{2}):(?P<m>\d{2}):(?P<s>\d{2})[,\.](?P<ms>\d{3})$")
    _range_re = re.compile(
        r"^\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})(?:\s+.*)?$"
    )

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_mode": (["text", "file"],),
                "subtitles_srt": ("STRING", {"multiline": True, "default": ""}),
                "srt_file": ("STRING", {"default": "", "placeholder": "ex: segments.srt"}),
                "start_index": ("INT", {"default": 1, "min": 1, "step": 1}),
                "end_index": ("INT", {"default": -1, "min": -1, "step": 1}),
                "join_n": ("INT", {"default": 1, "min": 1, "step": 1}),
                "skip_empty_text": ("BOOLEAN", {"default": True}),
                "skip_zero_duration": ("BOOLEAN", {"default": True}),
            }
        }

    RETURN_TYPES = ("STRING", "FLOAT", "FLOAT", "FLOAT")
    RETURN_NAMES = ("text", "duration", "start", "end")
    OUTPUT_IS_LIST = (True, True, True, True)

    FUNCTION = "process"
    CATEGORY = "audio/subtitles"

    def _parse_time(self, t: str) -> float:
        t = (t or "").strip().replace(".", ",")
        m = self._time_re.match(t)
        if not m:
            raise ValueError(f"Timestamp inválido: {t!r}")
        h = int(m.group("h"))
        mi = int(m.group("m"))
        s = int(m.group("s"))
        ms = int(m.group("ms"))
        return h * 3600.0 + mi * 60.0 + s + (ms / 1000.0)

    def _load_srt_text(self, input_mode, subtitles_srt, srt_file) -> str:
        if input_mode == "file":
            if not srt_file or not os.path.exists(srt_file):
                raise ValueError(f"Arquivo SRT não encontrado: {srt_file}")
            with open(srt_file, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        return subtitles_srt or ""

    def _parse_srt(self, srt_text: str):
        s = (srt_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
        if not s:
            return []

        blocks = re.split(r"\n\s*\n", s)
        items = []
        fallback_index = 1

        for block in blocks:
            lines = [ln.rstrip("\n") for ln in block.split("\n")]
            lines = [ln for ln in lines if ln.strip() != ""]
            if len(lines) < 2:
                continue

            idx = None
            try:
                idx = int(lines[0].strip())
                time_line_start = 1
            except Exception:
                idx = None
                time_line_start = 0

            time_i = None
            for i in range(time_line_start, len(lines)):
                if self._range_re.match(lines[i]):
                    time_i = i
                    break
            if time_i is None:
                continue

            m = self._range_re.match(lines[time_i])
            start_t = self._parse_time(m.group(1))
            end_t = self._parse_time(m.group(2))
            dur = max(0.0, end_t - start_t)
            text = "\n".join(lines[time_i + 1 :]).strip()

            if idx is None:
                idx = fallback_index
                fallback_index += 1
            else:
                fallback_index = max(fallback_index, idx + 1)

            items.append(
                {
                    "index": int(idx),
                    "start": float(start_t),
                    "end": float(end_t),
                    "duration": float(dur),
                    "text": text,
                }
            )

        items.sort(key=lambda x: x["index"])
        return items

    def process(
        self,
        input_mode,
        subtitles_srt,
        srt_file,
        start_index,
        end_index,
        join_n,
        skip_empty_text,
        skip_zero_duration,
    ):
        srt_text = self._load_srt_text(input_mode, subtitles_srt, srt_file)
        items = self._parse_srt(srt_text)
        if not items:
            raise ValueError("SRT vazio ou inválido")

        start_index = max(1, int(start_index))
        end_index = int(end_index)
        join_n = max(1, int(join_n))

        if end_index == -1:
            end_index = items[-1]["index"]
        if end_index < start_index:
            raise ValueError(f"end_index ({end_index}) < start_index ({start_index})")

        sliced = []
        for it in items:
            idx = it["index"]
            if idx < start_index:
                continue
            if idx > end_index:
                break
            sliced.append(it)

        groups = [sliced[i : i + join_n] for i in range(0, len(sliced), join_n)]

        out_texts, out_durs, out_starts, out_ends = [], [], [], []

        for g in groups:
            if not g:
                continue

            start_t = float(g[0]["start"])
            end_t = float(g[-1]["end"])
            dur = max(0.0, end_t - start_t)

            if skip_zero_duration and dur <= 0.0:
                continue

            parts = []
            for it in g:
                txt = (it.get("text") or "").strip()
                if skip_empty_text and txt == "":
                    continue
                parts.append(txt)

            text_joined = "\n".join(parts).strip()
            if skip_empty_text and text_joined == "":
                continue

            out_texts.append(text_joined)
            out_durs.append(dur)
            out_starts.append(start_t)
            out_ends.append(end_t)

        return (out_texts, out_durs, out_starts, out_ends)


class PlanTTSSpeeds:
    """
    Calcula speeds para tentar fazer o TTS caber dentro de cada duração.

    Convenção mantida:
    - speed menor => fala mais rápida
    """

    _word_re = re.compile(r"\b[\wÀ-ÿ']+\b", re.UNICODE)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "texts": ("STRING",),
                "durations": ("FLOAT",),
                "words_per_second": ("FLOAT", {"default": 2.6, "min": 0.5, "max": 10.0, "step": 0.1}),
                "punct_pause_sec": ("FLOAT", {"default": 0.10, "min": 0.0, "max": 0.5, "step": 0.01}),
                "safety": ("FLOAT", {"default": 0.98, "min": 0.5, "max": 1.2, "step": 0.01}),
                "min_speed": ("FLOAT", {"default": 0.10, "min": 0.01, "max": 2.0, "step": 0.01}),
                "max_speed": ("FLOAT", {"default": 1.00, "min": 0.05, "max": 3.0, "step": 0.01}),
            }
        }

    RETURN_TYPES = ("FLOAT",)
    RETURN_NAMES = ("speeds",)
    OUTPUT_IS_LIST = (True,)

    INPUT_IS_LIST = (True, True, False, False, False, False, False)

    FUNCTION = "plan"
    CATEGORY = "audio/subtitles"

    def _scalar(self, x):
        while isinstance(x, list) and len(x) > 0:
            x = x[0]
        return x

    def _as_list(self, x):
        if isinstance(x, list):
            # flatten 1 nível se vier [[...], [...]]
            if len(x) > 0 and isinstance(x[0], list):
                out = []
                for part in x:
                    out.extend(part if isinstance(part, list) else [part])
                return out
            return x
        return [x]

    def _count_words(self, s: str) -> int:
        return len(self._word_re.findall(s or ""))

    def _count_punct(self, s: str) -> int:
        return sum((s or "").count(ch) for ch in [".", ",", ";", ":", "!", "?"])

    def _clamp(self, x, lo, hi):
        return max(lo, min(hi, x))

    def _align_lists(self, texts, durations):
        texts = [str(t or "").strip() for t in self._as_list(texts)]
        durations = [float(d) for d in self._as_list(durations)]

        nt, nd = len(texts), len(durations)
        if nt == 0 or nd == 0:
            return [], []

        # broadcast quando um lado é 1
        if nt > 1 and nd == 1:
            durations = durations * nt
        elif nt == 1 and nd > 1:
            texts = texts * nd

        # se ainda assim estiver diferente, corta no menor
        n = min(len(texts), len(durations))
        return texts[:n], durations[:n]

    def plan(self, texts, durations, words_per_second, punct_pause_sec, safety, min_speed, max_speed):
        words_per_second = float(self._scalar(words_per_second))
        punct_pause_sec = float(self._scalar(punct_pause_sec))
        safety = float(self._scalar(safety))
        min_speed = float(self._scalar(min_speed))
        max_speed = float(self._scalar(max_speed))

        texts_aligned, durations_aligned = self._align_lists(texts, durations)
        if not texts_aligned:
            raise ValueError("Entrada vazia: texts ou durations")
        if words_per_second <= 0:
            raise ValueError("words_per_second deve ser > 0")

        speeds = []

        for t, dur in zip(texts_aligned, durations_aligned):
            words = self._count_words(t)
            punct = self._count_punct(t)

            pred = (words / words_per_second) + (punct * punct_pause_sec)
            pred = max(0.05, pred)

            target = max(0.0, float(dur)) * safety

            # speed menor => mais rápido
            sp = target / pred
            sp = self._clamp(sp, min_speed, max_speed)
            speeds.append(sp)

        return (speeds,)


class AssembleAudioByTimeline:
    """
    Monta o áudio final por timeline (start/end), preservando gaps do SRT.

    - Cada trecho é ajustado para caber exatamente em (end-start).
    - Depois é colocado no buffer final em start_sample.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audios": ("AUDIO",),
                "starts": ("FLOAT",),
                "ends": ("FLOAT",),
                "overlap_mode": (["overwrite", "mix"], {"default": "overwrite"}),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    OUTPUT_IS_LIST = (False,)
    INPUT_IS_LIST = (True, True, True, False)

    FUNCTION = "assemble"
    CATEGORY = "audio/subtitles"

    def _ensure_3d(self, w: torch.Tensor) -> torch.Tensor:
        if not isinstance(w, torch.Tensor):
            raise TypeError(f"waveform precisa ser torch.Tensor, veio {type(w)}")
        if w.dim() == 1:
            return w.unsqueeze(0).unsqueeze(0)
        if w.dim() == 2:
            return w.unsqueeze(0)
        if w.dim() == 3:
            if w.shape[0] == 1:
                return w
            raise ValueError(f"waveform batch>1 não esperado aqui: {tuple(w.shape)}")
        raise ValueError(f"waveform com shape inesperado: {tuple(w.shape)}")

    def _resample_3d(self, w3: torch.Tensor, target_samples: int) -> torch.Tensor:
        if target_samples <= 0:
            return w3[..., :0]
        cur = int(w3.shape[-1])
        if cur == target_samples:
            return w3
        dtype = w3.dtype
        out = torch.nn.functional.interpolate(w3, size=int(target_samples), mode="linear", align_corners=False)
        return out.to(dtype)

    def _fit_to_samples(self, w3: torch.Tensor, target_samples: int) -> torch.Tensor:
        cur = int(w3.shape[-1])
        if cur > target_samples:
            return self._resample_3d(w3, target_samples)
        if cur < target_samples:
            missing = target_samples - cur
            silence = torch.zeros((w3.shape[0], w3.shape[1], missing), device=w3.device, dtype=w3.dtype)
            return torch.cat([w3, silence], dim=-1)
        return w3

    def assemble(self, audios, starts, ends, overlap_mode):
        flat = []
        for a in audios:
            w = a["waveform"]
            sr = a["sample_rate"]
            if isinstance(w, torch.Tensor) and w.dim() == 3 and w.shape[0] > 1:
                for i in range(w.shape[0]):
                    flat.append({"waveform": w[i].unsqueeze(0), "sample_rate": sr})
            else:
                flat.append(a)
        audios = flat

        if len(audios) != len(starts) or len(audios) != len(ends):
            raise ValueError(f"Mismatch: audios={len(audios)} starts={len(starts)} ends={len(ends)}")
        if len(audios) == 0:
            raise ValueError("Lista de áudios vazia")

        sample_rate = int(audios[0]["sample_rate"])
        for a in audios:
            if int(a["sample_rate"]) != sample_rate:
                raise ValueError("Sample rates diferentes não são suportados")

        max_end = max(float(e) for e in ends)
        total_samples = int(round(max_end * sample_rate))

        w0 = self._ensure_3d(audios[0]["waveform"])
        ch = int(w0.shape[1])
        out = torch.zeros((1, ch, total_samples), device=w0.device, dtype=w0.dtype)

        for a, st, en in zip(audios, starts, ends):
            st = float(st)
            en = float(en)
            dur = max(0.0, en - st)

            start_s = int(round(st * sample_rate))
            if start_s < 0:
                start_s = 0

            target_s = int(round(dur * sample_rate))
            if target_s <= 0:
                continue

            w3 = self._ensure_3d(a["waveform"])

            if int(w3.shape[1]) != ch:
                if int(w3.shape[1]) == 1 and ch > 1:
                    w3 = w3.repeat(1, ch, 1)
                elif int(w3.shape[1]) > 1 and ch == 1:
                    w3 = w3.mean(dim=1, keepdim=True)
                else:
                    raise ValueError(f"Channel mismatch: out_ch={ch} clip_ch={int(w3.shape[1])}")

            w3 = self._fit_to_samples(w3, target_s)

            end_s = start_s + target_s
            if end_s > out.shape[-1]:
                extra = end_s - out.shape[-1]
                pad = torch.zeros((1, ch, extra), device=out.device, dtype=out.dtype)
                out = torch.cat([out, pad], dim=-1)

            if overlap_mode == "mix":
                out[..., start_s:end_s] = out[..., start_s:end_s] + w3
            else:
                out[..., start_s:end_s] = w3

        return ({"waveform": out, "sample_rate": sample_rate},)


class FitAudioToDuration:
    """
    Força o áudio a ter exatamente target_duration (segundos).
    - Se estiver maior: acelera/encurta via resample (interpolate)
    - Se estiver menor: adiciona silêncio
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "target_duration": ("FLOAT", {"default": 5.0, "min": 0.0, "step": 0.1}),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "fit"
    CATEGORY = "audio"

    def _ensure_3d(self, w: torch.Tensor) -> torch.Tensor:
        if not isinstance(w, torch.Tensor):
            raise TypeError(f"waveform precisa ser torch.Tensor, veio {type(w)}")
        if w.dim() == 1:
            return w.unsqueeze(0).unsqueeze(0)
        if w.dim() == 2:
            return w.unsqueeze(0)
        if w.dim() == 3:
            return w
        raise ValueError(f"waveform com shape inesperado: {tuple(w.shape)}")

    def _resample_3d(self, w3: torch.Tensor, target_samples: int) -> torch.Tensor:
        if target_samples <= 0:
            return w3[..., :0]
        cur = int(w3.shape[-1])
        if cur == target_samples:
            return w3
        dtype = w3.dtype
        out = torch.nn.functional.interpolate(w3, size=int(target_samples), mode="linear", align_corners=False)
        return out.to(dtype)

    def fit(self, audio, target_duration):
        waveform = audio["waveform"]
        sample_rate = int(audio["sample_rate"])

        w3 = self._ensure_3d(waveform)
        target_samples = int(round(float(target_duration) * sample_rate))
        cur = int(w3.shape[-1])

        if cur > target_samples:
            w3 = self._resample_3d(w3, target_samples)
        elif cur < target_samples:
            missing = target_samples - cur
            silence = torch.zeros((w3.shape[0], w3.shape[1], missing), device=w3.device, dtype=w3.dtype)
            w3 = torch.cat([w3, silence], dim=-1)

        return ({"waveform": w3, "sample_rate": sample_rate},)
    

class LoadMediaAudioWithPath:
    """
    Carrega áudio de arquivo de áudio OU extrai áudio de vídeo via ffmpeg.
    - Entrada: uploaded_file (nome do arquivo salvo no input/), start_time, duration
    - Saídas:
        audio: {"waveform": Tensor(1,C,T), "sample_rate": int}
        duration: duração REAL do áudio retornado (segundos)
        start_time: o start_time usado (segundos)
        file_path: caminho absoluto do arquivo carregado (input/<uploaded_file>)
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "uploaded_file": ("STRING", {"default": ""}),
                "start_time": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),
                "duration": ("FLOAT", {"default": 0.0, "min": 0.0, "step": 0.1}),  # 0 = até o fim
            }
        }

    RETURN_TYPES = ("AUDIO", "FLOAT", "FLOAT", "STRING")
    RETURN_NAMES = ("audio", "duration", "start_time", "file_path")
    FUNCTION = "load"
    CATEGORY = "video/audio"

    def _read_wav_16bit(self, path: str):
        with wave.open(path, "rb") as wf:
            sr = int(wf.getframerate())
            ch = int(wf.getnchannels())
            n = int(wf.getnframes())
            raw = wf.readframes(n)

        x = np.frombuffer(raw, dtype=np.int16)
        if ch > 1:
            x = x.reshape(-1, ch)  # (T, C)
        else:
            x = x.reshape(-1, 1)   # (T, 1)

        x = (x.astype(np.float32) / 32768.0)      # [-1, 1)
        x = np.transpose(x, (1, 0))               # (C, T)
        w = torch.from_numpy(x).unsqueeze(0)      # (1, C, T)
        return w, sr

    def _run_ffmpeg_extract(self, in_path: str, out_wav: str, start_time: float, duration: float):
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin"]

        # Para buscar mais rápido em arquivos grandes (coloca -ss antes do -i)
        if start_time > 0:
            cmd += ["-ss", str(start_time)]

        cmd += ["-i", in_path]

        # Duração do trecho
        if duration > 0:
            cmd += ["-t", str(duration)]

        # Só áudio, WAV PCM 16-bit (facilita leitura com o módulo wave)
        cmd += ["-vn", "-acodec", "pcm_s16le", out_wav]

        subprocess.run(cmd, check=True, capture_output=True, text=True)

    def load(self, uploaded_file, start_time, duration):
        uploaded_file = (uploaded_file or "").strip()
        start_time = float(start_time)
        duration = float(duration)

        input_dir = folder_paths.get_input_directory()
        file_path = os.path.join(input_dir, uploaded_file)

        if uploaded_file == "":
            raise ValueError("uploaded_file vazio. Use o botão 'choose file to upload' (JS) ou digite o nome do arquivo salvo no input/.")

        if not os.path.exists(file_path):
            raise ValueError(f"Arquivo não encontrado no input/: {file_path}")

        out_dir = folder_paths.get_output_directory()
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix="__extract.wav", dir=out_dir)
        tmp_wav = tmp.name
        tmp.close()

        try:
            self._run_ffmpeg_extract(file_path, tmp_wav, start_time, duration)
            w, sr = self._read_wav_16bit(tmp_wav)
        finally:
            try:
                os.remove(tmp_wav)
            except Exception:
                pass

        real_duration = float(w.shape[-1]) / float(sr) if int(w.shape[-1]) > 0 else 0.0
        audio = {"waveform": w, "sample_rate": int(sr)}
        return (audio, real_duration, start_time, file_path)


try:
    import pkgutil
    import num2words as _n2w
    from num2words import num2words
except Exception:
    _n2w = None
    num2words = None


class NumbersToWords:
    _cached_langs = None

    @classmethod
    def _available_langs(cls):
        if cls._cached_langs is not None:
            return cls._cached_langs

        langs = []
        if _n2w is not None:
            pkg_path = getattr(_n2w, "__path__", None)
            if pkg_path:
                for m in pkgutil.iter_modules(pkg_path):
                    if m.name.startswith("lang_"):
                        langs.append(m.name[len("lang_"):])

        if not langs:
            langs = ["en", "pt", "pt_BR"]

        # garante que pt_BR exista como opção (evita validation do workflow antigo)
        if "pt_BR" not in langs:
            langs.append("pt_BR")
        if "pt" not in langs:
            langs.append("pt")

        # remove duplicados mantendo ordem
        seen = set()
        out = []
        for x in langs:
            x = (x or "").strip()
            if x and x not in seen:
                seen.add(x)
                out.append(x)

        cls._cached_langs = out
        return out

    @classmethod
    def INPUT_TYPES(cls):
        langs = cls._available_langs()
        default_lang = "pt_BR" if "pt_BR" in langs else langs[0]
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": ""}),
                "enabled": ("BOOLEAN", {"default": True}),
                "lang": (langs, {"default": default_lang}),
                "custom_lang": ("STRING", {"default": ""}),
                "only_integers": ("BOOLEAN", {"default": True}),
                "fallback_lang": ("STRING", {"default": "en"}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)

    # ComfyUI vai passar TODOS os inputs como lista, numa única chamada. [web:144]
    INPUT_IS_LIST = True
    OUTPUT_IS_LIST = (True,)

    FUNCTION = "convert"
    CATEGORY = "text"

    def _scalar(self, x, default=None):
        # pega o primeiro item se vier lista (ou default se lista vazia)
        while isinstance(x, list):
            if len(x) == 0:
                return default
            x = x[0]
        return x if x is not None else default

    def _as_text_list(self, x):
        # aceita: "abc" -> ["abc"], ["a","b"] -> ["a","b"], [[...]] -> [...]
        if isinstance(x, list):
            if len(x) > 0 and isinstance(x[0], list):
                out = []
                for part in x:
                    out.extend(part if isinstance(part, list) else [part])
                return [str(t or "") for t in out]
            return [str(t or "") for t in x]
        return [str(x or "")]

    def _n2w_safe(self, n, lang, fallback_lang):
        try:
            return num2words(n, lang=lang)
        except NotImplementedError:
            return num2words(n, lang=fallback_lang)

    def _convert_one(self, s: str, lang: str, only_integers: bool, fallback_lang: str) -> str:
        s = s or ""

        if only_integers:
            pattern = re.compile(r"(?<![\wÀ-ÿ])(\d+)(?![\wÀ-ÿ])", re.UNICODE)

            def repl(m):
                n = int(m.group(1))
                return self._n2w_safe(n, lang, fallback_lang)

            return pattern.sub(repl, s)

        pattern = re.compile(r"(?<![\wÀ-ÿ])(\d+(?:[.,]\d+)?)(?![\wÀ-ÿ])", re.UNICODE)

        def repl(m):
            raw = m.group(1).replace(",", ".")
            try:
                n = float(raw) if "." in raw else int(raw)
            except Exception:
                return m.group(0)
            return self._n2w_safe(n, lang, fallback_lang)

        return pattern.sub(repl, s)

    def convert(self, text, enabled, lang, custom_lang, only_integers, fallback_lang):
        if num2words is None:
            raise RuntimeError("num2words não está instalado. Instale com: pip install num2words")

        texts = self._as_text_list(text)
        enabled = bool(self._scalar(enabled, True))
        lang = str(self._scalar(lang, "en") or "en")
        custom_lang = str(self._scalar(custom_lang, "") or "")
        only_integers = bool(self._scalar(only_integers, True))
        fallback_lang = str(self._scalar(fallback_lang, "en") or "en")

        if not enabled:
            return (texts,)

        chosen_lang = (custom_lang.strip() or lang)

        out = []
        for s in texts:
            out.append(self._convert_one(s, chosen_lang, only_integers, fallback_lang))
        return (out,)

class ReplaceVideoAudioFromAUDIO:
    # Permite que o nó seja “final” no grafo (não depende de estar conectado em outro nó)
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video_path": ("STRING", {"default": ""}),
                "audio": ("AUDIO",),
                "output_name": ("STRING", {"default": "video_com_novo_audio"}),
                "container": (["mp4", "mkv", "mov"], {"default": "mp4"}),
                "audio_codec": (["aac", "copy"], {"default": "aac"}),
                "audio_bitrate": ("STRING", {"default": "192k"}),
                "shortest": ("BOOLEAN", {"default": True}),
            }
        }

    # Sem saídas
    RETURN_TYPES = ()
    RETURN_NAMES = ()

    FUNCTION = "mux"
    CATEGORY = "video/audio"

    def _write_wav_16bit(self, path, waveform: torch.Tensor, sample_rate: int):
        # waveform: (B,C,T) ou (C,T) ou (T)
        if waveform.dim() == 1:
            waveform = waveform.unsqueeze(0).unsqueeze(0)
        elif waveform.dim() == 2:
            waveform = waveform.unsqueeze(0)
        elif waveform.dim() != 3:
            raise ValueError(f"waveform shape inesperado: {tuple(waveform.shape)}")

        w = waveform[0].detach().cpu().float()  # (C,T)
        c, t = w.shape

        x = w.transpose(0, 1).contiguous().numpy()  # (T,C)
        x = np.clip(x, -1.0, 1.0)
        x_i16 = (x * 32767.0).astype(np.int16)

        with wave.open(path, "wb") as wf:
            wf.setnchannels(int(c))
            wf.setsampwidth(2)
            wf.setframerate(int(sample_rate))
            wf.writeframes(x_i16.tobytes())

    def _unique_path(self, out_dir: str, base: str, ext: str) -> str:
        base = (base or "video_com_novo_audio").strip()
        ext = (ext or "mp4").lstrip(".")

        p0 = os.path.join(out_dir, f"{base}.{ext}")
        if not os.path.exists(p0):
            return p0

        i = 1
        while True:
            p = os.path.join(out_dir, f"{base}_{i}.{ext}")
            if not os.path.exists(p):
                return p
            i += 1

    def mux(self, video_path, audio, output_name, container, audio_codec, audio_bitrate, shortest):
        if not video_path or not os.path.exists(video_path):
            raise ValueError(f"video_path inválido (não encontrado): {video_path}")

        out_dir = folder_paths.get_output_directory()
        out_path = self._unique_path(out_dir, output_name, container)

        waveform = audio["waveform"]
        sample_rate = int(audio["sample_rate"])

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix="__tmp.wav", dir=out_dir)
        tmp_wav = tmp.name
        tmp.close()

        self._write_wav_16bit(tmp_wav, waveform, sample_rate)

        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", tmp_wav,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
        ]

        if audio_codec == "copy":
            cmd += ["-c:a", "copy"]
        else:
            cmd += ["-c:a", audio_codec, "-b:a", audio_bitrate]

        if shortest:
            cmd += ["-shortest"]

        cmd += [out_path]

        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        finally:
            try:
                os.remove(tmp_wav)
            except Exception:
                pass

        # Sem saída; mas mostra o caminho no painel "ui" (opcional)
        return {"ui": {"output_path": [out_path]}, "result": ()}
