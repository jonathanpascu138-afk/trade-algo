"""Raumbild für die Website von GP/Entrümpelung.

Ein leerer Raum, Fensterlicht von links, in der Ecke lehnt ein Besen.
Der Besen ist im Bild genau so geneigt wie der Schrägstrich der Schrift
Ysabeau (15,35 Grad), er ist der Strich in „GP/“.

Aufruf (Python 3.13 mit dem Paket bpy 5.3.1):
    python raum.py quer ziel.png [breite] [strahlen]
    python raum.py hoch ziel.png [breite] [strahlen]
Zum Prüfen von Einzelheiten geht als fünfter Wert ein Ausschnitt, z. B. 0.7,0.1,0.9,0.4

Maße in Metern: x nach rechts, y in die Tiefe, z nach oben.
Rückwand bei y = 0, rechte Wand bei x = RECHTS, Boden bei z = 0.
"""
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector

BILD = sys.argv[1]
ZIEL = sys.argv[2]
BREITE = int(sys.argv[3]) if len(sys.argv) > 3 else 640
STRAHLEN = int(sys.argv[4]) if len(sys.argv) > 4 else 48
TEIL = [float(t) for t in sys.argv[5].split(",")] if len(sys.argv) > 5 else None

RECHTS = 2.35
LINKS = -3.4
SCHRAEGSTRICH = math.radians(15.35)

# Ausschnitt auf der Rückwand: links, rechts, unten, oben. Kamera steht 6 m davor.
AUSSCHNITT = {
    "quer": dict(rahmen=(-2.12, 3.08, -0.72, 2.205), kamera=(0.45, -6.0, 1.30)),
    "hoch": dict(rahmen=(0.86, 2.86, -0.72, 2.835), kamera=(1.25, -6.0, 1.30)),
}[BILD]

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
szene = bpy.context.scene


def linear(hexfarbe):
    """#rrggbb nach linearem RGB."""
    werte = [int(hexfarbe[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(w / 12.92 if w <= 0.04045 else ((w + 0.055) / 1.055) ** 2.4 for w in werte) + (1.0,)


def material(name, farbe, rauheit, **mehr):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = linear(farbe)
    b.inputs["Roughness"].default_value = rauheit
    for k, w in mehr.items():
        b.inputs[k.replace("_", " ")].default_value = w
    return m, m.node_tree, b


def koerper(name, punkte, flaechen, mat, glatt=False):
    netz = bpy.data.meshes.new(name)
    netz.from_pydata([tuple(p) for p in punkte], [], flaechen)
    netz.materials.append(mat)
    if glatt:
        for f in netz.polygons:
            f.use_smooth = True
    o = bpy.data.objects.new(name, netz)
    szene.collection.objects.link(o)
    return o


def quader(name, a, b, mat, fase=0.0):
    (x0, y0, z0), (x1, y1, z1) = a, b
    p = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = koerper(name, p, f, mat)
    if fase:
        m = o.modifiers.new("Fase", "BEVEL")
        m.width, m.segments = fase, 4
    return o


def knoten(baum, art, **werte):
    k = baum.nodes.new(art)
    for n, w in werte.items():
        if n in k.inputs:
            k.inputs[n].default_value = w
        else:
            setattr(k, n, w)
    return k


# ---------------------------------------------------------------- Materialien
# Putz: matt, mit kaum sichtbarer Körnung
putz, t, b = material("Putz", "#ebeae5", 0.92)
rauschen = knoten(t, "ShaderNodeTexNoise", Scale=70.0, Detail=5.0, Roughness=0.62)
relief = knoten(t, "ShaderNodeBump", Strength=0.42, Distance=0.004)
ort = knoten(t, "ShaderNodeTexCoord")
t.links.new(ort.outputs["Object"], rauschen.inputs["Vector"])
t.links.new(rauschen.outputs["Fac"], relief.inputs["Height"])
t.links.new(relief.outputs["Normal"], b.inputs["Normal"])

leiste, _, _ = material("Leiste", "#eeeeea", 0.45)

# Grünsandstein: Platten mit schmaler Fuge, jede in leicht anderem Ton, fein gesprenkelt
stein, t, b = material("Gruensandstein", "#8f9b88", 0.5)
ort = knoten(t, "ShaderNodeTexCoord")
platten = knoten(t, "ShaderNodeTexBrick", Scale=1.0)
platten.offset, platten.squash = 0.5, 1.0
platten.inputs["Color1"].default_value = linear("#8f9586")
platten.inputs["Color2"].default_value = linear("#9ca193")
platten.inputs["Mortar"].default_value = linear("#7a8072")
platten.inputs["Mortar Size"].default_value = 0.0022
platten.inputs["Mortar Smooth"].default_value = 0.2
platten.inputs["Brick Width"].default_value = 0.90
platten.inputs["Row Height"].default_value = 0.60
korn = knoten(t, "ShaderNodeTexNoise", Scale=55.0, Detail=8.0, Roughness=0.7)
wolken = knoten(t, "ShaderNodeTexNoise", Scale=2.6, Detail=4.0, Roughness=0.6)
mix1 = knoten(t, "ShaderNodeMix", data_type="RGBA", blend_type="OVERLAY")
mix1.inputs[0].default_value = 0.22
mix2 = knoten(t, "ShaderNodeMix", data_type="RGBA", blend_type="OVERLAY")
mix2.inputs[0].default_value = 0.20
for z in (platten, korn, wolken):
    t.links.new(ort.outputs["Object"], z.inputs["Vector"])
t.links.new(platten.outputs["Color"], mix1.inputs[6])
t.links.new(korn.outputs["Fac"], mix1.inputs[7])
t.links.new(mix1.outputs[2], mix2.inputs[6])
t.links.new(wolken.outputs["Fac"], mix2.inputs[7])
t.links.new(mix2.outputs[2], b.inputs["Base Color"])
glanz = knoten(t, "ShaderNodeMapRange")
glanz.inputs["To Min"].default_value, glanz.inputs["To Max"].default_value = 0.24, 0.46
t.links.new(wolken.outputs["Fac"], glanz.inputs["Value"])
t.links.new(glanz.outputs["Result"], b.inputs["Roughness"])
fuge = knoten(t, "ShaderNodeBump", Strength=0.5, Distance=0.002, invert=True)
t.links.new(platten.outputs["Fac"], fuge.inputs["Height"])
t.links.new(fuge.outputs["Normal"], b.inputs["Normal"])

# Buche: die Maserung läuft in Längsrichtung, beim Stiel entlang z, beim Kopf entlang y
def buche(name, dehnung):
    m, t, b = material(name, "#d3ab78", 0.38)
    ort = knoten(t, "ShaderNodeTexCoord")
    strecken = knoten(t, "ShaderNodeMapping")
    strecken.inputs["Scale"].default_value = dehnung
    maser = knoten(t, "ShaderNodeTexNoise", Scale=1.0, Detail=5.0, Roughness=0.6)
    rampe = knoten(t, "ShaderNodeValToRGB")
    rampe.color_ramp.elements[0].position, rampe.color_ramp.elements[0].color = 0.32, linear("#b98a55")
    rampe.color_ramp.elements[1].position, rampe.color_ramp.elements[1].color = 0.68, linear("#dcb888")
    t.links.new(ort.outputs["Object"], strecken.inputs["Vector"])
    t.links.new(strecken.outputs["Vector"], maser.inputs["Vector"])
    t.links.new(maser.outputs["Fac"], rampe.inputs["Fac"])
    t.links.new(rampe.outputs["Color"], b.inputs["Base Color"])
    return m


holz_stiel = buche("Buche Stiel", (60.0, 60.0, 2.2))
holz_kopf = buche("Buche Kopf", (90.0, 4.5, 90.0))

borsten, _, _ = material("Borsten", "#de3c25", 0.40)

# ---------------------------------------------------------------- Raum
VORN, HOCH = -9.0, 3.6
koerper("Boden", [(LINKS, VORN, 0), (RECHTS, VORN, 0), (RECHTS, 0, 0), (LINKS, 0, 0)], [(0, 1, 2, 3)], stein)
koerper("Rueckwand", [(LINKS, 0, 0), (RECHTS, 0, 0), (RECHTS, 0, HOCH), (LINKS, 0, HOCH)], [(0, 1, 2, 3)], putz)
koerper("Wand rechts", [(RECHTS, VORN, 0), (RECHTS, 0, 0), (RECHTS, 0, HOCH), (RECHTS, VORN, HOCH)], [(0, 3, 2, 1)], putz)
quader("Leiste hinten", (LINKS, -0.014, 0.0), (RECHTS - 0.014, 0.0, 0.07), leiste, 0.003)
quader("Leiste rechts", (RECHTS - 0.014, VORN, 0.0), (RECHTS, 0.0, 0.07), leiste, 0.003)

# ---------------------------------------------------------------- Besen
RADIUS, STIEL = 0.0128, 1.42
DREHUNG = math.radians(33)                     # Stiel zeigt nach rechts hinten in die Ecke
NEIGUNG = math.atan(math.tan(SCHRAEGSTRICH) / math.cos(DREHUNG))
BORSTE, BLOCK = 0.078, 0.030                   # Borstenlänge, Dicke des Holzkopfs
LANG, TIEF = 0.40, 0.058

fuss = Vector((RECHTS - RADIUS - STIEL * math.sin(NEIGUNG) * math.cos(DREHUNG), -0.44, 0.0))
stand = Matrix.Translation(fuss) @ Matrix.Rotation(DREHUNG, 4, "Z")   # lokale x-Achse: Neigungsrichtung

# Holzkopf, lange Seite quer zur Neigung
kopf = quader("Kopf", (-TIEF / 2, -LANG / 2, BORSTE), (TIEF / 2, LANG / 2, BORSTE + BLOCK), holz_kopf, 0.009)
kopf.matrix_world = stand

# Stiel mit gerundetem Ende
n, ringe = 40, [(-0.012, RADIUS)] + [(STIEL - RADIUS * (1 - math.sin(w)), RADIUS * math.cos(w))
                                    for w in [i * math.pi / 2 / 10 for i in range(10)]]
punkte = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for z, r in ringe for k in range(n)]
flaechen = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
            for i in range(len(ringe) - 1) for k in range(n)]
flaechen.append(tuple((len(ringe) - 1) * n + k for k in range(n)))
stiel = koerper("Stiel", punkte, flaechen, holz_stiel, glatt=True)
stiel.matrix_world = stand @ Matrix.Translation((0, 0, BORSTE + BLOCK * 0.5)) @ Matrix.Rotation(NEIGUNG, 4, "Y")

# Borsten in Büscheln, unten leicht gespreizt und nicht ganz gleich lang
p, f = [], []
for reihe in range(5):
    for spalte in range(27):
        mx = -TIEF / 2 + 0.009 + reihe * (TIEF - 0.018) / 4
        my = -LANG / 2 + 0.010 + spalte * (LANG - 0.020) / 26
        for _ in range(34):
            w, r = random.uniform(0, 2 * math.pi), 0.0030 * math.sqrt(random.random())
            oben = Vector((mx + r * math.cos(w), my + r * math.sin(w), BORSTE + 0.002))
            weite = Vector((mx * 0.34 + random.gauss(0, 0.0032), my * 0.055 + random.gauss(0, 0.0032), 0))
            unten = oben + weite - Vector((0, 0, BORSTE + 0.002 - abs(random.gauss(0, 0.0012))))
            mitte = oben.lerp(unten, 0.5) - weite * 0.16
            for z, dicke in ((oben, 0.00052), (mitte, 0.00050), (unten, 0.00042)):
                for k in range(4):
                    p.append(z + Vector((dicke * math.cos(k * math.pi / 2), dicke * math.sin(k * math.pi / 2), 0)))
            s = len(p) - 12
            f += [(s + i * 4 + k, s + i * 4 + (k + 1) % 4, s + (i + 1) * 4 + (k + 1) % 4, s + (i + 1) * 4 + k)
                  for i in range(2) for k in range(4)]
koerper("Borsten", p, f, borsten, glatt=True).matrix_world = stand

# ---------------------------------------------------------------- Licht
# Himmel: gleichmäßig weich, damit die Wand ruhig bleibt
welt = bpy.data.worlds.new("Himmel")
szene.world = welt
welt.use_nodes = True
himmel = welt.node_tree.nodes["Background"]
himmel.inputs["Color"].default_value = (0.97, 0.985, 1.0, 1.0)
himmel.inputs["Strength"].default_value = 1.50

# Sonne: durch ein Fenster in der linken Wand
RICHTUNG = Vector((0.88, 0.40, -0.34)).normalized()
sonne = bpy.data.lights.new("Sonne", "SUN")
sonne.energy, sonne.angle, sonne.color = 2.3, math.radians(0.9), (1.0, 0.80, 0.56)
o = bpy.data.objects.new("Sonne", sonne)
o.rotation_euler = RICHTUNG.to_track_quat("-Z", "Y").to_euler()
szene.collection.objects.link(o)


def am_fenster(x, z):
    """Punkt auf der linken Wand, dessen Licht die Rückwand bei (x, 0, z) trifft."""
    s = (x - LINKS) / RICHTUNG.x
    return -s * RICHTUNG.y, z - s * RICHTUNG.z


# Linke Wand mit Fensteröffnung: Lichtfeld auf der Rückwand von x0 bis x1
y_nah, z_unten = am_fenster(1.02, 0.10)
y_fern, _ = am_fenster(3.10, 0.10)
z_oben = z_unten + 2.04
quader("Wand links unten", (LINKS - 0.12, VORN, 0), (LINKS, 0, z_unten), putz)
quader("Wand links oben", (LINKS - 0.12, VORN, z_oben), (LINKS, 0, 6.0), putz)
quader("Wand links hinten", (LINKS - 0.12, y_nah, z_unten), (LINKS, 0, z_oben), putz)
quader("Wand links vorn", (LINKS - 0.12, VORN, z_unten), (LINKS, y_fern, z_oben), putz)
steg = 0.026
ym, zm = (y_nah + y_fern) / 2, z_unten + (z_oben - z_unten) * 0.66
quader("Sprosse senkrecht", (LINKS - 0.05, ym - steg, z_unten), (LINKS - 0.01, ym + steg, z_oben), leiste)
quader("Sprosse quer", (LINKS - 0.05, y_fern, zm - steg), (LINKS - 0.01, y_nah, zm + steg), leiste)

# ---------------------------------------------------------------- Kamera: frontal, Senkrechte bleiben senkrecht
l, r, u, ob = AUSSCHNITT["rahmen"]
kx, ky, kz = AUSSCHNITT["kamera"]
kamera = bpy.data.cameras.new("Kamera")
kamera.sensor_fit, kamera.sensor_width = "HORIZONTAL", 36.0
kamera.lens = 36.0 * -ky / (r - l)
kamera.shift_x = ((l + r) / 2 - kx) / (r - l)
kamera.shift_y = ((u + ob) / 2 - kz) / (r - l)
o = bpy.data.objects.new("Kamera", kamera)
o.location, o.rotation_euler = (kx, ky, kz), (math.pi / 2, 0, 0)
szene.collection.objects.link(o)
szene.camera = o

# ---------------------------------------------------------------- Ausgabe
szene.render.engine = "CYCLES"
szene.cycles.device = "CPU"
szene.cycles.samples = STRAHLEN
szene.cycles.use_adaptive_sampling = True
szene.cycles.adaptive_threshold = 0.012
szene.cycles.use_denoising = True
szene.cycles.denoiser = "OPENIMAGEDENOISE"
szene.cycles.max_bounces = 8
szene.cycles.diffuse_bounces = 5
szene.render.resolution_x = BREITE
szene.render.resolution_y = round(BREITE * (ob - u) / (r - l))
szene.render.resolution_percentage = 100
if TEIL:
    szene.render.use_border = szene.render.use_crop_to_border = True
    (szene.render.border_min_x, szene.render.border_min_y,
     szene.render.border_max_x, szene.render.border_max_y) = TEIL
szene.view_settings.view_transform = "Standard"
szene.view_settings.look = "None"
szene.render.dither_intensity = 1.0
szene.render.image_settings.file_format = "PNG"
szene.render.image_settings.color_depth = "16"
szene.render.filepath = ZIEL
bpy.ops.render.render(write_still=True)
print("fertig", szene.render.resolution_x, szene.render.resolution_y)
