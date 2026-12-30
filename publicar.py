"""Publica en Instagram el primer reel de cola/ que todavía no esté en la cuenta.

Cada reel son dos archivos con el mismo nombre: 01-tema.mp4 y 01-tema.txt (el texto).
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = "https://graph.instagram.com/v25.0/"
COLA = Path(__file__).parent / "cola"


def api(ruta, datos=None):
    pedido = urllib.request.Request(
        API + ruta,
        data=json.dumps(datos).encode() if datos is not None else None,
        headers={"Authorization": "Bearer " + os.environ["IG_TOKEN"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram rechazó el pedido ({e.code}): {e.read().decode(errors='replace')}")


def igualar(texto):
    return " ".join((texto or "").split())


def siguiente(publicados):
    for video in sorted(COLA.glob("*.mp4")):
        guion = video.with_suffix(".txt")
        texto = guion.read_text(encoding="utf-8").strip() if guion.exists() else ""
        if not texto:
            print(f"Salteo {video.name}: falta su .txt")
        elif igualar(texto) not in publicados:
            return video, texto
    return None


def main():
    cuenta = api("me?fields=user_id,username")
    # shortcut: compara contra los últimos 100 posteos; si la cola guarda más de 100 reels viejos, borrarlos
    hechos = {igualar(m.get("caption")) for m in api("me/media?fields=caption&limit=100")["data"]}
    elegido = siguiente(hechos)
    if not elegido:
        print("No hay reels nuevos en la cola.")
        return
    video, texto = elegido
    url = "https://raw.githubusercontent.com/{}/{}/cola/{}".format(
        os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_SHA"], urllib.parse.quote(video.name)
    )
    if "--simular" in sys.argv:
        print(f"Simulación: publicaría {video.name} en @{cuenta['username']} con este texto:\n\n{texto}")
        return
    cid = api(f"{cuenta['user_id']}/media",
              {"media_type": "REELS", "video_url": url, "caption": texto, "is_ai_generated": True})["id"]
    for _ in range(10):
        time.sleep(30)
        estado = api(f"{cid}?fields=status_code,status")
        if estado["status_code"] == "FINISHED":
            break
        if estado["status_code"] != "IN_PROGRESS":
            sys.exit(f"Instagram no pudo procesar {video.name}: {estado}")
    else:
        sys.exit(f"{video.name} tardó demasiado; se reintenta en el próximo turno.")
    api(f"{cuenta['user_id']}/media_publish", {"creation_id": cid})
    print(f"Publicado {video.name} en @{cuenta['username']}")


if __name__ == "__main__":
    main()
