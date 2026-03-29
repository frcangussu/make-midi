import os
import shlex
import subprocess
import sys
from pathlib import Path


_LAST_DIR_FILE = Path.home() / ".cache" / "basic-pitch-lastdir"


def _load_last_dir():
    try:
        p = Path(_LAST_DIR_FILE.read_text(encoding="utf-8").strip())
        if p.is_dir():
            return p
    except Exception:
        return None
    return None


def _save_last_dir(directory: Path):
    try:
        _LAST_DIR_FILE.parent.mkdir(parents=True, exist_ok=True)
        _LAST_DIR_FILE.write_text(str(directory), encoding="utf-8")
    except Exception:
        pass


def _run(cmd, *, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, text=True)
    if p.returncode != 0:
        raise SystemExit(p.returncode)


def _choose_audio_path():
    audio_path = None

    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()

        initialdir = _load_last_dir()
        audio_path = filedialog.askopenfilename(
            title="Selecione um arquivo de áudio",
            initialdir=str(initialdir) if initialdir else None,
            filetypes=[
                ("Áudio", "*.mp3 *.wav *.flac *.m4a *.aac *.ogg"),
                ("Todos os arquivos", "*"),
            ],
        )
        root.destroy()
    except ModuleNotFoundError:
        audio_path = None

    if audio_path is not None:
        if not audio_path:
            raise SystemExit(0)
        p = Path(audio_path).expanduser().resolve()
        _save_last_dir(p.parent)
        return p

    # audio_files = []
    # for ext in ("*.mp3", "*.wav", "*.flac", "*.m4a", "*.aac", "*.ogg"):
    #     audio_files.extend(Path(".").glob(ext))
    # audio_files = sorted(set(audio_files))

    # if audio_files:
    #     print("Arquivos de áudio encontrados na pasta:")
    #     for i, p in enumerate(audio_files, start=1):
    #         print(f"{i}: {p.name}")
    #     escolha = input("Digite o número do arquivo ou um caminho completo: ").strip()
    #     if escolha.isdigit() and 1 <= int(escolha) <= len(audio_files):
    #         return audio_files[int(escolha) - 1].resolve()
    #     if escolha:
    #         return Path(escolha).expanduser().resolve()

    # escolha = input("Digite o caminho do arquivo de áudio: ").strip()
    # if not escolha:
    #     raise SystemExit(1)
    # return Path(escolha).expanduser().resolve()


def main():
    audio_in = _choose_audio_path()
    if not audio_in.exists():
        print(f"Arquivo não encontrado: {audio_in}")
        raise SystemExit(1)

    out_dir = audio_in.parent
    wav_mono = out_dir / f"{audio_in.stem}_mono.wav"
    final_mid = out_dir / f"{audio_in.stem}.mid"

    print(f"Entrada: {audio_in}")
    print(f"WAV mono: {wav_mono}")
    print(f"MIDI final: {final_mid}")

    # 1) Converter para WAV mono (mais estável pro modelo)
    # -ac 1: mono
    # -ar 44100: sample rate
    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(audio_in),
        "-ac",
        "1",
        "-ar",
        "44100",
        str(wav_mono),
    ]

    try:
        _run(ffmpeg_cmd)
    except FileNotFoundError:
        print("ffmpeg não encontrado. Instale com: sudo apt install ffmpeg")
        raise SystemExit(1)

    # Remover saídas anteriores para evitar o comportamento do basic-pitch de pular quando o arquivo já existe
    for p in out_dir.glob(f"{wav_mono.stem}*basic_pitch*.mid"):
        try:
            p.unlink()
        except FileNotFoundError:
            pass

    # 2) Rodar Basic Pitch
    # O comando 'basic-pitch' precisa existir no PATH.
    # Se você instalou dentro de um venv, ative o venv antes de rodar este script.
    basic_pitch_cmd = [
        "basic-pitch",
        str(out_dir),
        str(wav_mono),
    ]

    try:
        _run(basic_pitch_cmd)
    except FileNotFoundError:
        print(
            "basic-pitch não encontrado no PATH.\n"
            "Sugestões:\n"
            "- Ative o ambiente onde instalou: source venv-basicpitch/bin/activate\n"
            "- Ou instale: pip install basic-pitch (em Python compatível 3.7-3.11)"
        )
        raise SystemExit(1)

    # Tentar localizar o MIDI gerado pelo Basic Pitch
    mid_candidates = sorted(out_dir.glob(f"{wav_mono.stem}*.mid"))
    if mid_candidates:
        print("MIDI(s) gerado(s):")
        for p in mid_candidates:
            print(f"- {p}")

    midi_to_play = mid_candidates[0] if mid_candidates else None
    if midi_to_play is not None:
        try:
            import pretty_midi

            pm = pretty_midi.PrettyMIDI(str(midi_to_play))
            for ins in pm.instruments:
                if not ins.is_drum:
                    ins.program = 0

            if final_mid.exists():
                final_mid.unlink()
            pm.write(str(final_mid))
            midi_to_play = final_mid
            print(f"MIDI com piano aplicado: {midi_to_play}")

            for p in mid_candidates:
                try:
                    p.unlink()
                except FileNotFoundError:
                    pass
            try:
                wav_mono.unlink()
            except FileNotFoundError:
                pass
        except ModuleNotFoundError:
            print(
                "pretty_midi não está instalado no venv-basicpitch.\n"
                "Instale com: pip install pretty_midi"
            )
        except Exception as e:
            print(f"Falha ao aplicar piano no MIDI: {e}")
    elif final_mid.exists():
        midi_to_play = final_mid

    try:
        target_dir = (midi_to_play.parent if midi_to_play is not None else out_dir)
        if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            subprocess.Popen(["xdg-open", str(target_dir)])
    except Exception:
        pass

    # Perguntar se deseja tocar
    resp = input("Deseja tocar o MIDI com timidity? (s/N): ").strip().lower()
    if resp == "s":
        if midi_to_play is None:
            print("Não encontrei automaticamente o .mid para tocar.")
            raise SystemExit(1)

        try:
            p = subprocess.Popen(["timidity", str(midi_to_play)])
            try:
                p.wait()
            except KeyboardInterrupt:
                try:
                    p.terminate()
                except Exception:
                    pass
                raise SystemExit(130)
        except FileNotFoundError:
            print("timidity não encontrado. Instale com: sudo apt install timidity")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
