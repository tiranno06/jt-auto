"""Peint les pièces manquantes de la panoplie « spectacle » (gratuit : modèle libre FLUX.2 klein 4B, poids officiels safetensors, sur processeur).
    python moteur/peindre_spectacle.py sortie [part] [parts]      -> sortie/<nom>.png ; ensuite : python moteur/spectacle_pieces.py sortie
Lancé à la main par « Peindre la panoplie » (.github/workflows/panoplie.yml), plusieurs machines gratuites se partagent la liste."""
import gc, os, sys, time, zlib
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI))
import spectacle_catalogue as C


def a_faire(sortie, part=0, parts=1):
    """Pièces absentes de panoplie/ et de sortie ; un lieu et ses trois états restent sur la même machine."""
    faits = {f.rsplit(".", 1)[0] for d in (os.path.join(ICI, "..", "panoplie"), sortie) if os.path.isdir(d) for f in os.listdir(d)}
    J = C.travaux()
    if os.environ.get("PANOPLIE_PERSOS", "0") != "1": J = [j for j in J if j["n"][:2] in ("d_", "g_", "o_") and j["n"][2:] not in C.HUMAINS]   # lieux, apparitions, objets : les personnages restent les croquis de la chaîne
    manque = {j["n"] for j in J} - faits; besoin = {r for j in J if j["n"] in manque for r in j.get("r", []) if not os.path.exists(f"{sortie}/{r}.png")}
    groupes = sorted({j["n"][:-2] if j["n"].startswith("d_") else j["n"] for j in J if j["n"] in manque}, key=lambda g: (not g.startswith("d_"), zlib.crc32(g.encode())))
    a_moi = set(groupes[part::parts]); return [j for j in J if (j["n"] in manque or j["n"] in besoin) and (j["n"][:-2] if j["n"].startswith("d_") else j["n"]) in a_moi]


def main(sortie, part=0, parts=1, modele=os.environ.get("KLEIN") or "black-forest-labs/FLUX.2-klein-4B", limite=float(os.environ.get("HEURES") or 5.3) * 3600):
    import torch
    from PIL import Image
    from diffusers import Flux2KleinPipeline
    t0 = time.time(); os.makedirs(sortie, exist_ok=True); J = a_faire(sortie, part, parts); print(len(J), "peintures pour cette machine", flush=True)
    if not J: return
    dt = torch.bfloat16; P = Flux2KleinPipeline.from_pretrained(modele, transformer=None, vae=None, torch_dtype=dt); E = {}
    with torch.no_grad():
        for j in J:
            if j["p"] not in E: E[j["p"]] = P.encode_prompt(prompt=j["p"], device="cpu", num_images_per_prompt=1, max_sequence_length=224)[0]
    del P; gc.collect(); print("descriptions lues", round(time.time() - t0), "s", flush=True)
    P = Flux2KleinPipeline.from_pretrained(modele, text_encoder=None, tokenizer=None, torch_dtype=dt); P.set_progress_bar_config(disable=True)
    for j in J:
        t = time.time(); kw = {}
        if t - t0 > limite: print("temps écoulé : le reste au prochain lancement", flush=True); break
        if j.get("r"): kw["image"] = [Image.open(f"{sortie}/{r}.png").convert("RGB").resize((432, 768), 3) for r in j["r"]]
        with torch.no_grad(): im = P(prompt_embeds=E[j["p"]], width=j["s"][0], height=j["s"][1], num_inference_steps=4, generator=torch.Generator().manual_seed(int(os.environ.get("GRAINE") or 6)), **kw).images[0]
        im.save(f"{sortie}/{j['n']}.png"); print(j["n"], round(time.time() - t), "s", flush=True)


if __name__ == "__main__": main(sys.argv[1], *map(int, sys.argv[2:4]))
