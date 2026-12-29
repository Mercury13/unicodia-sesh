import fontforge
import psMat
import os
import shutil

TEMPFILENAME = '~UnicodiaSesh.ttf'
OUTFILENAME = 'UnicodiaSesh.ttf'
HINTER = 'c:/Soft/ttfautohint.exe'
INKSCAPE = 'c:/Program Files/Inkscape/bin/inkscape.com'

# These pairs are known to be bad
BAD_JSESH_HIEROS = {
    0x13BD4: "F128",   # cauldron? → udder
    0x13BDA: "F132B",  # IDK
    0x13F29: "N31h",   # flowers in circular road
}
BAD_JSESH_KEYS = BAD_JSESH_HIEROS.keys()

fontforge.runInitScripts()
font = fontforge.activeFont()
nHandGlyphs = sum(1 for _ in font.glyphs())
nSelfIntersecting = 0

log = open('sesh.log', 'w')

# checks whether codepoint is good
def isCpGood(code):
    return ((code >= 0x13000) and (code <= 0x1342F)) \
        or ((code >= 0x13460) and (code <= 0x143FF));

log.write("Loading SVG\n");

NO_SVG = -1000

def getSvgHeight(fname, errmsg):
    """
        Gets SVG’s height in units
        No complete XML parsing
        Very basic error checking
    """
    # Read data
    if not os.path.isfile(fname):
        if errmsg is None:
            return NO_SVG
        raise Exception(f'{errmsg}: {fname}')
    f = open(fname, 'r')
    data = f.read()
    f.close()
    # Try to get data
    trigger1a = 'height="'
    trigger2 =  '"'
    trigger1b = "height='"   # same length!
    pos1 = data.find(trigger1a)
    if (pos1 < 0):
        pos1 = data.find(trigger1b)
        trigger2 = "'"
        if (pos1 < 0):
            raise Exception('Cannot find trigger1: {}'.format(fname))
    pos1 += len(trigger1a)
    # debug: raise Exception("{}:{}".format(fname, pos1))
    pos2 = data.find(trigger2, pos1)
    sNumber = data[pos1:pos2]
    # Some SVGs have measurement unit under 'height'
    if (sNumber.endswith('px') or sNumber.endswith('pt')):
        sNumber = sNumber[:-2]
    return float(sNumber)

# @return  [+] smth was deleted
def removeSmallPaths(layer, maxSize):
    nPaths = len(layer)
    wasDel = False
    for i in reversed(range(nPaths)):
        contour = layer[i]
        # Small, probably traces of intersections?
        [x1,y1,x2,y2] = contour.boundingBox()
        if (x2 - x1 <= maxSize) and (y2 - y1 <= maxSize):
            del layer[i]
            wasDel = True
    return wasDel

def removeObviousPaths(layer):
    nPaths = len(layer)
    for i in reversed(range(nPaths)):
        contour = layer[i]
        # Closed?
        if not contour.closed:
            del layer[i]
    removeSmallPaths(layer, 2)

SIMPVALUE = 0.8
BIGSMALLVALUE = 5

def removeMicroIntersections(layer):
    nContours = len(layer)
    for i in reversed(range(nContours)):
        contour = layer[i]
        selfInter = contour.selfIntersects()
        if selfInter:
            # just do whatever possible
            tempLayer = fontforge.layer()
            tempLayer += contour.dup()
            if len(tempLayer) != 1:
                raise Exception('Temp layer has !=1 contours')
            tempLayer.removeOverlap()
            removeSmallPaths(tempLayer, BIGSMALLVALUE)
            # Managed to get empty layer? Probably just reverse contour?
            if (len(tempLayer) != 1) or tempLayer.selfIntersects():
                tempLayer = fontforge.layer()
                tempLayer += contour.dup()
                tempLayer[0].reverseDirection()
                tempLayer.removeOverlap()
                removeSmallPaths(tempLayer, BIGSMALLVALUE)
            # Got exactly one, replace
            if (len(tempLayer) == 1) and not tempLayer.selfIntersects():
                layer[i] = tempLayer[0]

# General dimensions
CELLHEIGHT = 1000
CELLWIDTH = 1100
BRKHEIGHT = 1200  # brackets’ height
BOTTOMHANG = 100
BEARING = 50
SMALL_BEARING = 35
V_THRESHOLD = CELLHEIGHT - BOTTOMHANG * 2
# General height-limited (=positive)
MICROSCOPIC = 320
TEENY = 400
TINY = 500
SMALL = 650
SMOKER = 700
MEDIUM = 800
# Special height-limited
DRINKING = 750
LOAF = 700
SMALL_TIT = 700
BUCKLER = 800
BOWSTRING = 800
COILED_ROPE = 800
BENT = 825
BOWING = 950
# General width-limited (=negative)
NORMAL = -CELLWIDTH
SQUARE = -1000
HEMHEM = -1160
HARE_NO_WHISKERS = -1131
MEDWIDE = -1250
WIDE = -1400
EVERYBIT = -1500  # squeeze out every bit of width
# Special width-limited
ARM = -1000
GOAT_CALF = -1200
SUN_HILL = -1200
SMALL_DONKEY = -1220
TAILLESS_DONKEY = -1240
MED_DONKEY = -1300  # donkeys with folded/outstretched legs are somehow equal
BUBALIS = -1150
COILED_WIDE = -1450

GLYPH_SIZES = {
    # EGYP MAIN -- A: Man
    0x13009: MEDWIDE,  # tired
    0x13010: SQUARE,  # corpse
    0x13012: SQUARE, 0x13013: BOWING,  # horiz man / bowing man
    0x1303F: SQUARE,  0x13040: SQUARE, # lying mummy
    # D: parts of human
    0x13076: MEDIUM,  # head in profile
    0x1307D: MEDWIDE, 0x1307E: MEDWIDE, # eyes in rectangle
    0x13081: TEENY, 0x13082: TEENY, 0x13084: TEENY, # parts of eyes
    0x13086: MEDIUM,  # parts of eyes
    0x13088: MEDIUM, 0x13089: MEDIUM, 0x1308A: MEDIUM, # ears and faces
    0x13091: SMALL_TIT,  # tit
    0x1309C: WIDE,  # 2 arms
    0x130AC: SQUARE,  # fist
    0x130B0: WIDE,  #finger…
    0x130B6: EVERYBIT, 0x130B7: SQUARE,  # fingers
    0x130C3: MEDIUM, 0x130C4: MEDIUM,  # IDK, limit them by height
    0x130CD: MEDWIDE, 0x130CE: MEDWIDE, 0x130CF: EVERYBIT, 0x130D0: EVERYBIT, 0x130D1: MEDWIDE, # rings
    # E: mammals
    0x130D2: MEDWIDE, 0x130D3: WIDE, 0x130D4: MEDWIDE, 0x130D5: MEDWIDE,  # cows
    0x130D6: MEDWIDE, 0x130D7: MEDWIDE, 0x130D8: MEDWIDE,
    0x130D9: GOAT_CALF, 0x130DA: GOAT_CALF,  # goats w/o beard
    0x130DB: MEDWIDE, 0x130DC: MEDWIDE, 0x130DD: MEDWIDE, 0x130DE: MEDWIDE,  # bubalis, cow, sheep
    0x130DF: MEDWIDE,  # pig…
    0x130E1: MEDWIDE, 0x130E2: MEDWIDE, 0x130E3: MEDWIDE, 0x130E4: MEDWIDE,  # jackal
    0x130E5: MEDWIDE,  # jackal
    0x130EB: WIDE, 0x130EC: MEDWIDE, 0x130ED: MEDWIDE, 0x130EE: WIDE, 0x130EF: MEDWIDE, # misc. animals
    0x130F0: MEDWIDE,  # elephant
    0x130F6: MEDWIDE, 0x130F7: MEDWIDE,  # goat, monkey
    0x130F9: MEDWIDE, 0x130FA: SQUARE,  # hare
    # F: parts of mammals
    0x13105: MEDWIDE,  # ram’s head
    0x13114: MEDIUM, 0x13115: MEDIUM,  # animal’s ears
    0x1312B: WIDE,  # some kind of spine
    0x13132: SQUARE, 0x13133: SQUARE, 0x13134: SQUARE, 0x13135: SQUARE,  # intestine
    0x13136: SQUARE, 0x13137: SQUARE, 0x13138: SQUARE,  # intestine
    # G: birds
    0x13140: MEDWIDE, 0x13141: MEDWIDE, # vultures
    0x1314B: MEDWIDE,  # bark of Sokar
    0x1314C: MEDWIDE, 0x1314D: MEDWIDE, 0x1314E: MEDWIDE, 0x1314F: MEDWIDE,  # monuments of falcon
    0x13152: EVERYBIT, 0x13154: WIDE, 0x13155: WIDE, 0x13156: WIDE,  0x13157: WIDE, # more birds
    0x1315A: MEDWIDE, 0x1315B: MEDWIDE,  # and more birds
    0x1315F: MEDWIDE,  # flamingo
    0x13162: EVERYBIT,  # storks
    0x13167: MEDWIDE,  # cormorant
    0x13170: MEDWIDE,  # some seagull
    0x13172: WIDE,  # chick+bread, legacy
    0x13174: WIDE, 0x13175: WIDE, 0x13176: WIDE,  # chicks
    0x13178: WIDE, 0x13179: WIDE,  # ducklings
    0x1317A: WIDE,  # ducks
    0x1317C: MEDWIDE,  # goose
    0x1317E: MEDWIDE,  # plucked duck
    # H: parts of birds
    0x1317F: MEDIUM, 0x13180: MEDIUM, 0x13181: MEDIUM, 0x13182: MEDIUM, 0x13183: MEDWIDE,  # misc
    0x13187: MEDIUM,  #egg
    # I: reptiles
    0x13188: MEDWIDE, 0x13189: MEDWIDE, 0x1318A: WIDE, 0x1318B: MEDWIDE, 0x1318C: MEDWIDE, 0x1318D: WIDE,  # lizard, turtle, croc
    0x1318E: SMALL,  # croc scale
    0x13191: MEDWIDE,  # viper
    0x13199: MEDWIDE, 0x1319A: MEDWIDE,  # snakes
    # K: fish
    0x1319B: MEDWIDE, 0x1319C: MEDWIDE, 0x1319D: MEDWIDE, 0x1319E: MEDWIDE, 0x1319F: MEDWIDE,  # misc fishes
    0x131A0: SMALL,  # fish scale
    0x131A2: MEDWIDE,  # catfish
    # L: lesser animals
    0x131A9: MEDIUM, 0x131AA: MEDIUM,  # bivalves
    # M: plants
    0x131BE: WIDE, 0x131BF: EVERYBIT, 0x131C0: EVERYBIT,  # flowers counting
    0x131D1: MEDWIDE,  # two stalks
    0x131E0: MEDWIDE,  # grains
    # N: geography
    0x131F2: SQUARE,  # sky
    0x131F3: MEDIUM,   # sun
    0x131F4: MEDWIDE,  # uraeus
    0x131F7: MEDIUM, 0x131F8: MEDIUM,  # moon
    0x13205: TEENY,
    0x1320D: SUN_HILL,  # sun behind hill
    0x1320E: SMALL,  # small slope
    0x13211: MEDIUM,  # clay
    0x13214: MEDWIDE, 0x13215: MEDIUM,  # some metal
    0x1321E: MEDIUM, 0x1321F: MEDIUM,  # wells
    # Nu/Ul: coats of arms
    0x13230: WIDE,  # Nl16: hanging fishtail
    0x13248: WIDE,  # Nu17: hanging jackal’s tail
    # O: buildings
    0x1326A: MEDWIDE,  # portico with 7 uraei
    0x13275: MEDIUM,  # pedestal of sun
    0x1327E: WIDE,  # four Y-poles
    0x1328B: MEDIUM,  # corner
    0x1328E: WIDE,  # double stairs
    0x13292: MEDIUM, 0x13293: MEDIUM,  # dome
    0x13295: SMALL,  # enclosed mound
    0x13296: SMALL,  # village
    0x13297: MEDIUM,  # threshing floor
    0x13298: MEDIUM, 0x13299: MEDIUM,  # same, simplified
    # P: ships
    0x1329B: MEDWIDE, 0x1329C: MEDWIDE,  # basic boat
    0x1329D: MEDWIDE,  # ship under sail
    0x1329E: MEDWIDE, 0x1329F: MEDWIDE,  # sacred ship
    0x132A0: MEDWIDE,  # fisher’s boat
    0x132A6: MEDIUM,  # rudder oar
    # Q: furniture
    0x132AA: SMALL,  # stool
    # R: religious
    0x132B8: SMOKER,  # cup w/smoke
    # S: clothing and decorations
    0x132DD: MEDIUM,  # broad collar
    0x132E9: MEDIUM,  # seal
    0x132EC: MEDWIDE,  # cartouche + 2 flails
    0x13306: MEDIUM,  # Arafat hat
    # T: weapons
    0x13312: MEDWIDE, 0x13313: MEDWIDE, 0x13314: MEDWIDE,  # bows
    0x1331D: WIDE,  # chariot
    0x13328: MEDIUM,  # butcher’s block
    # U: tools
    0x1334A: SMALL,
    # V: ropes
    0x13364: MEDWIDE, 0x13365: WIDE, 0x13366: MEDWIDE, 0x13367: MEDWIDE,  # rope counting
    0x13368: WIDE, 0x13369: WIDE, 0x1336A: WIDE, 0x1336B: EVERYBIT,  # rope counting
    0x13371: SMALL, 0x13372: SMALL, 0x13373: MEDIUM,  # rope coils
    0x13375: MEDIUM,  # coil + bread
    0x13376: MEDIUM,  # round cartouche
    0x13377: MEDWIDE,  # oblong cartouche
    0x13378: SMALL,  # part of cartouche
    0x13382: EVERYBIT,  # looped cord
    0x13385: MEDIUM,  # hobble + crossbar
    0x13386: SMALL, 0x1338A: MEDWIDE, 0x1338B: MEDWIDE, 0x1338C: WIDE, 0x1338D: WIDE,  # counting hobbles
    0x13390: MEDWIDE, 0x13391: WIDE, 0x13392: EVERYBIT,  # counting hobbles
    0x133A3: MEDWIDE,  # frail
    0x133A4: SMALL,  # some bag
    0x133A6: SMALL, 0x133A7: MEDIUM,  # another bag
    0x133A9: MEDIUM,  # bandage
    # W: vessels
    0x133A0: SQUARE,  # small version of bowl with square
    0x133B2: SQUARE,  # small version of bowl with square
    0x133B6: SMALL,  # some really craggy vessel
    0x133B8: MEDIUM, 0x133B9: MEDIUM,  # jug
    0x133BA: SMALL, 0x133BB: SMALL,  # cup
    0x133BC: SMALL, 0x133BD: SMALL, 0x133BE: SMALL,  # some other pots
    0x133C3: WIDE,  # three water jugs
    0x133C5: EVERYBIT,  # four water jugs
    0x133CA: MEDIUM,  # jug
    0x133CC: SMALL,  # well-known round jug
    # X: food
    0x133CF: TEENY,  # Ukrainian bread :)
    0x133D6: MEDIUM, 0x133D7: MEDIUM,  # round breads
    0x133D8: MEDIUM,  # half bread
    # Y: culture items
    0x133E0: MEDWIDE, 0x133E1: SMALL,  # board game
    # Z: marks
    0x133EF: SMALL,  # backslash
    0x133F2: SMALL,  # spiral
    0x133F3: TINY,  # oval
    0x133F7: MEDIUM,  # reverse F
    0x133F9: TINY,  # backslash stroke
    # Aa: misc
    0x1340D: MEDIUM,  # some circle
    0x1341E: TINY,  # some short half
    0x1341F: MEDIUM,  # lid
    0x13421: MEDIUM,  # instrument looking like earphones
    # EGYP A
    # A: man
    0x1347B: MEDWIDE, 0x1347C: MEDWIDE,
    0x13481: MEDWIDE,
    0x1348E: MEDWIDE,
    0x134AA: BENT, 0x134AB: BENT,  # bent men
    0x134AF: BENT,  # bent man
    0x134BE: SQUARE, 0x134C0: MEDWIDE, 0x134C1: MEDWIDE,
    0x134C2: WIDE,  0x134C3: WIDE,  0x134C5: WIDE,
    0x134F4: MEDWIDE,
    0x134FA: WIDE,
    0x13518: MEDWIDE,  # pouring
    0x1351B: WIDE, 0x1351C: WIDE, 0x1351D: WIDE, 0x1351E: WIDE,  # pouring
    0x1352E: WIDE,  # man w/grindstone, no need to squeeze
    0x13537: MEDWIDE,  # building, want surely height-limited
    0x13539: MEDWIDE,  # building, same
    0x13548: EVERYBIT,  # scribe
    0x1354D: WIDE,  # butcher
    0x135BB: MEDWIDE,
    0x135BD: WIDE,
    0x135D3: MEDWIDE,
    0x135C4: MEDWIDE, 0x135C5: MEDWIDE, 0x135C6: MEDWIDE, 0x135C7: MEDWIDE,
    0x135D9: MEDWIDE,  # subdue
    0x135DC: EVERYBIT, 0x135DD: EVERYBIT,  # multiple captives
    0x135FB: WIDE,  # harp player
    0x13605: WIDE,  # hunter / standing
    0x13606: EVERYBIT, # hunter / sitting
    0x13609: WIDE, 0x1360A: WIDE, 0x1360B: WIDE, 0x1360C: EVERYBIT,
    0x13610: EVERYBIT,  # men with plough
    0x13612: MEDWIDE,  # boy on lying bull
    0x13615: EVERYBIT,
    0x13617: WIDE, 0x13618: WIDE, 0x1361A: WIDE,
    0x1361C: WIDE,
    0x13625: WIDE,
    0x136A4: WIDE,
    0x136C4: MEDWIDE, 0x136C5: MEDWIDE, 0x136C6: MEDWIDE, 0x136C7: MEDWIDE, 0x136C8: MEDWIDE, # some lying
    0x136CC: WIDE,  # king w/staves, barely fit into WIDE
    0x136CE: EVERYBIT,
    0x136D0: MEDWIDE,  # sex
    0x136D1: WIDE, 0x136D2: EVERYBIT,
    # B: woman
    0x1371B: MEDIUM,
    0x13744: SQUARE,  # acrobat
    0x13746: MEDIUM, 0x13747: MEDIUM,  # bent women
    # C: god
    0x1378C: WIDE,
    0x137E3: WIDE, 0x137E4: WIDE, 0x137E5: WIDE, 0x137E6: WIDE,  # millions
    0x137EF: MEDWIDE, # millions
    0x137F1: MEDWIDE, 0x137F2: MEDWIDE, # millions
    0x137F6: MEDWIDE, # millions
    0x137F8: MEDWIDE, 0x137F9: MEDWIDE, # millions
    0x13801: MEDWIDE, # millions
    0x13856: WIDE,
    0x13872: WIDE,
    0x138BE: WIDE,
    0x13923: WIDE, 0x13924: WIDE,
    0x1392A: EVERYBIT,  # woman holding sky
    0x1392B: EVERYBIT, 0x1392C: EVERYBIT,  # conversation
    # D: parts of human
    0x1392D: MEDIUM, 0x1392E: SMALL, 0x1392F: SMALL,  # heads
    0x13937: MEDIUM,  0x13938: MEDIUM,  # simple head/arms, want the same way as 3C
    0x1393C: MEDIUM,
    0x13944: MEDWIDE, 0x13945: SQUARE, 0x13946: SQUARE,  # head + arm
    0x13948: MEDWIDE, 0x13949: WIDE, 0x1394A: MEDWIDE,
    0x1395F: DRINKING,  # drinking head+arms
    0x1396A: MEDIUM, 0x1396B: MEDIUM, 0x1396C: MEDIUM, 0x1396D: MEDIUM, 0x1396E: MEDWIDE,
    0x13973: WIDE,
    0x1397B: WIDE,
    0x13981: MEDWIDE, 0x13982: MEDWIDE, 0x13983: MEDWIDE, 0x13984: MEDWIDE,
    0x1398F: MICROSCOPIC,
    0x1399F: SMALL,
    0x139C2: WIDE, 0x139C3: ARM,  # arms
    0x139C9: ARM, # arms
    0x139F6: EVERYBIT,
    0x139F8: WIDE,
    0x139FC: SMALL,
    0x13A05: SMALL,
    0x13A0A: SMALL, 0x13A0B: SMALL, 0x13A0C: MEDIUM,  # testicles
    0x13A0D: SMALL, 0x13A0E: SMALL, 0x13A0F: MEDIUM,  # vulva
    0x13A17: MEDIUM, 0x13A18: MEDIUM, # smth on feet: wanted consistent size?
    0x13A31: SMALL,  # toe
    0x13A34: SMALL,  # windpipe
    # E: mammals
    0x13A39: MED_DONKEY,  # donkeys
    0x13A41: TAILLESS_DONKEY, 0x13A42: SMALL_DONKEY, 0x13A43: SMALL_DONKEY,  # more donkeys
    0x13A53: CELLHEIGHT,
    0x13A7B: BUBALIS,  # newborn bubalis
    0x13A85: WIDE,
    0x13AAB: GOAT_CALF,  #goat
    0x13A54: WIDE, 0x13A55: WIDE, 0x13A56: WIDE, 0x13A58: WIDE,
    0x13A85: EVERYBIT,
    0x13A9F: WIDE, 0x13AA0: WIDE, 0x13AA1: WIDE,  # cats holding smth
    0x13ABB: MEDWIDE,  # hyena
    0x13ABD: HARE_NO_WHISKERS, 0x13ABE: HARE_NO_WHISKERS, 0x13ABF: MEDWIDE,  # hares
    0x13B0C: WIDE,  # two monkeys
    0x13B21: MEDWIDE,  #sphinx on basket
    0x13B26: MEDWIDE,  # sphinx-lady
    0x13B2D: EVERYBIT,  # oxen plowing
    0x13B3C: WIDE,  # attacking bull
    0x13B59: WIDE,
    # F: parts of mammals
    0x13B5B: WIDE,
    0x13B60: MEDIUM,
    0x13B69: WIDE,
    0x13B73: WIDE,  # two cows’ heads
    0x13B74: MEDWIDE, 0x13B75: MEDWIDE,  # push-pull cow
    0x13B93: WIDE, 0x13B94: WIDE,
    0x13BAA: WIDE, 0x13BAB: WIDE,
    0x13BB1: MEDIUM,
    0x13BC3: TINY,
    0x13BCB: SMALL, 0x13BCC: WIDE,
    0x13BD4: SMALL,
    0x13BD9: MEDWIDE,  # some sort of heart
    0x13BF8: SMALL,
    0x13BE4: MEDWIDE,  # spine?
    0x13BFA: MEDIUM, 0x13BFB: MEDIUM,
    0x13C05: TINY, 0x13C06: TINY,
    0x13C08: SMALL,
    0x13C27: WIDE, 0x13C28: CELLHEIGHT,
    0x13C2E: MEDIUM, 0x13C2F: MEDIUM,  # low-detail owls
    0x13C31: MEDWIDE,
    0x13C3A: EVERYBIT,
    0x13CBF: MEDWIDE, 0x13CC0: MEDWIDE,  # sitting falcons
    0x13CCF: NORMAL,  # short-tailed bird
    0x13CE1: MEDIUM, 0x13CE2: MEDWIDE,  # ducks
    0x13CF7: MEDWIDE, 0x13CF8: EVERYBIT,  # lapwings
    0x13D2B: MEDIUM, 0x13D2C: MEDIUM, 0x13D2D: MEDIUM,
    # I: amphibians/reptiles
    0x13D2F: MEDWIDE, 0x13D30: WIDE,  # snake god - lizard
    0x13D4D: SMALL, 0x13D4E: SMALL, 0x13D4F: TINY,
    0x13D61: MEDWIDE,
    0x13D65: MEDWIDE,
    0x13D7F: EVERYBIT,
    0x13D97: WIDE,
    0x13DA9: MEDWIDE,  # two bows as four cobras
    0x13DB4: MEDWIDE,  # snake w/just 2 coils
    0x13DBE: MEDWIDE,  # wide snake is too much
    0x13DC5: EVERYBIT, 0x13DC6: EVERYBIT,
    0x13DC9: MEDIUM,
    # K: fish
    0x13DD2: MEDIUM,
    # L: bug
    0x13DE4: EVERYBIT,
    0x13DF7: SQUARE,
    # M: plants
    0x13E0C: MEDIUM,
    0x13E11: MEDWIDE,  # some long branch
    0x13E2B: MEDIUM, 0x13E2C: MEDIUM, 0x13E2D: MEDIUM,
    0x13E2F: MEDIUM, 0x13E30: MEDIUM, 0x13E31: MEDIUM, 0x13E32: MEDIUM, 0x13E33: MEDIUM,
    0x13E35: WIDE,
    0x13E37: WIDE,
    0x13E46: SMALL,
    0x13E64: SMALL,
    0x13E85: MEDIUM,
    0x13EA3: SMALL, 0x13EA4: SMALL,
    0x13EA8: MEDWIDE,
    0x13EAB: SMALL,
    0x13EB8: MEDWIDE,  # vine on trellis
    0x13EBE: MEDIUM,
    0x13EE7: MEDWIDE, 0x13EE8: MEDWIDE,
    0x13EF5: TINY,
    0x13F44: MEDIUM, 0x13F45: MEDIUM,  # wells
    0x13F47: MEDIUM,
    0x13F4B: MEDIUM,
    0x13F50: MEDWIDE, 0x13F51: MEDWIDE, 0x13F52: MEDWIDE, # building plans
    0x13F74: WIDE, # overthrow wall, not really enough width
    0x13F97: MEDWIDE,  # portico with 7 uraei
    0x13FD7: MEDWIDE,
    0x13FEF: EVERYBIT,  # gate of lions
    0x14004: MEDWIDE,
    0x14015: MEDIUM,  # threshing floor + village
    0x14016: MEDIUM,  # another version of threshing floor
    0x140CA: MEDIUM,
    0x140F5: WIDE, 0x140F6:WIDE, 0x140F7: WIDE, 0x140F8: WIDE,
    0x140F9: SMOKER, 0x140FA: MEDIUM,
    0x140FE: EVERYBIT,
    # S: clothing and decorations
    0x14165: MEDWIDE,  # cap w/uraeus, canvas-bounded
    0x1416B: NORMAL, 0x1416C: HEMHEM, 0x1416D: HEMHEM,  # Hemhem crown
    0x14178: WIDE, 0x14179: WIDE,  # feathers on horns
    0x1417F: WIDE,  # more feathers on horns
    0x14180: MEDWIDE, 0x14181: MEDWIDE,
    0x14183: MEDWIDE, 0x14184: MEDWIDE,
    0x14191: MEDWIDE,  # one of the necklaces
    0x141AB: MEDWIDE,  # some knot
    0x141B5: WIDE, 0x141B6: EVERYBIT,
    0x141F1: MEDIUM,
    # T: weapons
    0x14202: BUCKLER,
    0x14224: BOWSTRING, 0x14225: BOWSTRING, 0x14226: BOWSTRING, 0x14227: BOWSTRING, 0x14228: BOWSTRING,  # bowstrings
    0x1428E: MEDIUM,
    # U: tools
    0x14295: SMALL,  # buckle?
    0x142D8: MEDIUM,
    0x1431B: MEDIUM,
    # V: ropes
    0x1431E: SMALL,
    0x14321: MEDIUM,
    0x14324: WIDE,
    0x14326: MEDIUM, 0x14327: MEDIUM, 0x14328: SMALL, 0x14329: MEDWIDE,
    0x1432A: COILED_ROPE, 0x1432B: COILED_WIDE, 0x1432C: COILED_ROPE,
    0x14356: SMALL,
    # W: vessels
    0x14369: MEDIUM, 0x1436A: MEDIUM,
    0x1436D: MEDIUM,
    0x1437C: MEDWIDE, 0x1437D: WIDE, 0x1437E: WIDE,  # water racks
    0x1438B: MEDWIDE,
    0x1438D: MEDIUM, 0x1438E: SMALL, 0x1438F: MEDIUM,
    0x14392: MEDIUM, 0x14393: MEDIUM, 0x14394: MEDIUM,  # misc. vessels
    0x14399: MEDIUM, 0x1439A: MEDIUM, 0x1439B: MEDIUM, 0x1439C: MEDIUM,   # pointed vessels
    0x1439F: MEDIUM, 0x143A0: MEDIUM, 0x143A1: MEDIUM,
    0x143A7: MEDIUM,
    0x143AE: MEDIUM, 0x143AF: MEDIUM,  # misc. vessels
    0x143B4: MEDIUM,
    0x143BA: MEDIUM,
    0x143BC: MEDIUM,
    0x143C0: MEDIUM,
    0x143CA: MEDIUM, 0x143CB: LOAF, 0x143CC: LOAF,  # loafs
    0x143CE: SMALL,
    0x143D4: MEDWIDE, 0x143D5: MEDIUM,
    0x143DF: MEDIUM, 0x143E0: SMALL, # empty circles
    0x143EE: MEDIUM,
    0x143F5: WIDE,
}

# Brackets: they are taller than normal chars and have different bearings
BRK_OPEN = 1
BRK_CLOSE = -1

BRK_INFO = {
    0x13258: BRK_OPEN  * 280, 0x13259: BRK_OPEN  * 200, 0x1325A: BRK_OPEN  * 200,  # walls 1
    0x1325B: BRK_CLOSE * 200, 0x1325C: BRK_CLOSE * 200, 0x1325D: BRK_CLOSE * 280,  # walls 2
    0x13286: BRK_OPEN * 180,  0x13287: BRK_CLOSE * 180,  # round fortified walls
    0x13288: BRK_OPEN * 280,  0x13289: BRK_CLOSE * 280,  # square fortified walls
    0x13379: BRK_OPEN * 170,  0x1337A: BRK_CLOSE * 170, 0x1337B: BRK_CLOSE * 170,  # cartouches
    0x1342F: BRK_OPEN * 170,  # leftover cartouche
}

def glyphSize(cp):
    if cp in GLYPH_SIZES:
        return GLYPH_SIZES[cp]
    if cp in BRK_INFO:
        return BRKHEIGHT
    if (cp >= 0x13A4C) and (cp <= 0x13A59):
        return MEDWIDE  # animal of Seth
    if (cp >= 0x13A36) and (cp <= 0x13B28):
        return WIDE     # donkeys, goats, lions, mice, sphinxes, crocodiles
    if (cp >= 0x13B29) and (cp <= 0x13B58):
        return MEDWIDE     # bulls
    if (cp >= 0x13B97) and (cp <= 0x13BA0):
        return MEDWIDE  # architectural (?) donkeys
    if (cp >= 0x13B91) and (cp <= 0x13BA1):
        return WIDE     # horses, lions, elephants
    if (cp >= 0x13C0B) and (cp <= 0x13D0E):
        return WIDE     # birds
    if (cp >= 0x13D17) and (cp <= 0x13D1F):
        return MEDIUM   # birds’ heads
    if (cp >= 0x13D32) and (cp <= 0x13D48):
        return WIDE     # crocodiles
    if (cp >= 0x13DB0) and (cp <= 0x13E01):
        return WIDE     # snakes, fish, beetles
    if (cp >= 0x1401A) and (cp <= 0x1407A):
        return MEDWIDE     # boats
    return -CELLWIDTH  # default CELLWIDTH × CELLHEIGHT

def fixBearings(glyph, cp):
    leftBearing = BEARING
    rightBearing = BEARING
    # Squeezing every bit → smaller bearings
    if cp in GLYPH_SIZES:
        if GLYPH_SIZES[cp] < WIDE:
            leftBearing = SMALL_BEARING
            rightBearing = SMALL_BEARING
    # Have brackets → take from table
    if cp in BRK_INFO:
        what = BRK_INFO[cp]
        if what > 0:
            rightBearing = -what
        elif what < 0:
            leftBearing = what
    glyph.left_side_bearing = leftBearing
    glyph.right_side_bearing = rightBearing

# @return [+] OK
def improveGlyph(glyph, cp, logBad):
    global nSelfIntersecting
    fg = glyph.layers[1]
    # Remove open paths
    removeObviousPaths(fg)
    # Round and add extrema
    #fg.round()
    fg.addExtrema("all")
    #fg.round()
    # Simplify to get rid of poor extrema
    removeMicroIntersections(fg)
    fg.simplify(SIMPVALUE, ['mergelines'])
    # Hint
    glyph.foreground = fg
    fixBearings(glyph, cp)
    selfInter = glyph.selfIntersects()
    isOk = False
    if not selfInter:
        glyph.correctDirection()
        isOk = True
    elif logBad:
        nSelfIntersecting += 1
        log.write("CRIT: {} self-intersects, {} so far\n".format(
                glyph.glyphname, nSelfIntersecting))
    #glyph.removeOverlap()
    # Correct direction
    return isOk

NO_NOMINAL_HEIGHT = 99999

def fixupY(glyph, nominalHeight, checkCoord):
    # Hang properly
    [x1,y1,x2,y2] = glyph.boundingBox()
    if checkCoord and (abs(y1) > 1):  # some tolerance permitted
        raise Exception("Glyph does not lie on 0")
    # default
    actualHeight = y2 - y1
    actualY = y1
    # Taller than nominal → fixup actual dimensions
    if actualHeight > nominalHeight:
        actualY = max(0, y1)
        actualHeight = nominalHeight - actualY
    if actualHeight > V_THRESHOLD:
        wantedY = (V_THRESHOLD - actualHeight) / 2
        mat = psMat.translate(0, wantedY - actualY)
        glyph.transform(mat)
    elif actualY > 0:
        mat = psMat.translate(0, - actualY)
        glyph.transform(mat)

def fixSize(cp, glyph, svgHeight):
    mySize = glyphSize(cp)
    if (mySize < 0):
        [myWidth, myHeight] = [-mySize, CELLHEIGHT]
    else:
        [myWidth, myHeight] = [-MEDWIDE, mySize] # shrinking → give a bit leeway
    # Get transformation matrix
    mat1 = psMat.translate(0, svgHeight - 800)  # move over baseline
    mat2 = psMat.scale(myHeight / svgHeight) # And now to myHeight
    mat = psMat.compose(mat1, mat2)
    glyph.transform(mat)
    # Check width by ACTUAL (not requested) width
    [x1,y1,x2,y2] = glyph.boundingBox()
    actualWidth = x2 - x1
    actualHeight = y2 - y1
    if (actualWidth < 220) and (actualHeight < 220):
        log.write("{} is really small\n".format(
                glyph.glyphname))
    nominalHeight = svgHeight
    if actualWidth > myWidth:
        scale = myWidth / actualWidth
        mat = psMat.scale(scale)
        glyph.transform(mat)
    fixupY(glyph, myHeight, False)

def loadGlyph(glyph, cp, fname, svgHeight, logBad):
    glyph.importOutlines(fname, scale=False, correctdir=True)
    fixSize(cp, glyph, svgHeight)
    return improveGlyph(glyph, cp, logBad)

def newGlyph(font, code, glyphName):
    glyph = font.createChar(code)
    glyph.glyphname = glyphName
    return glyph

def loadMyGlyph(font, sHex, cp, svgName):
    """
        Load glyph created from scratch by user
        The glyph is surely pre-united (Path→Union), do not run InkScape
    """
    newGlyphName = "u{}".format(sHex.upper())
    glyph = newGlyph(font, cp, newGlyphName)
    newSvgHeight = getSvgHeight(svgName, 'Weird: cannot find SVG')
    loadGlyph(glyph, cp, svgName, newSvgHeight, True)

def checkLowPriority(fname):
    """
        Checks if low-priority MANUAL files are present.
        Cannot delete these files (they are man-made)
    """
    if os.path.exists(fname):   # More broad exists ere instead of isfile
        log.write("WARN: {} exists!\n".format(fname))

def checkAutoPriority(fname):
    """
        More automatic version of checkLowPriority
        Use when the file is created automatically.
        Machine made, machine took.
    """
    if os.path.isfile(fname):
        log.write("INFO: {} exists, deleting!\n".format(fname))
        os.remove(fname)

# Metrics for counting sticks
STICK_STEP_HALF = 100
STICK_STEP_FULL = STICK_STEP_HALF * 2
STICK_2ND_FLOOR = 500
STICK_2ND_STACK = 460 # Replicate fonts’ bhv: stacks closer than floors
NAME_STICK = "u133FA"
NAME_HSTICK = "u13404"

def fixupProgrammaticGlyph(glyph):
    """
        prerequisite: the glyph lies on Y=0
        returns always True for convenience
    """
    fixupY(glyph, NO_NOMINAL_HEIGHT, True)
    glyph.left_side_bearing = BEARING
    glyph.right_side_bearing = BEARING
    return True

def addRefRow(glyph, refName, x0, y0, stepX, stepY, count):
    for i in range(count):
        x = i * stepX + x0
        y = i * stepY + y0
        matrix = psMat.translate(x, y)
        glyph.addReference(refName, matrix)

# creates a programmatic char: odd two-storey sticks
# returns always True for convenience
def createOddSticks(font, code, name, nLower):
    glyph = newGlyph(font, code, name)
    addRefRow(glyph, NAME_STICK, STICK_STEP_HALF, 0, STICK_STEP_FULL, 0, nLower)
    addRefRow(glyph, NAME_STICK, 0, STICK_2ND_FLOOR, STICK_STEP_FULL, 0, nLower + 1)
    return fixupProgrammaticGlyph(glyph)

# creates a programmatic char: odd two-storey horz sticks
# returns always True for convenience
def createOddHsticks(font, code, name, nLower):
    glyph = newGlyph(font, code, name)
    addRefRow(glyph, NAME_HSTICK, 0, 0, 0, STICK_STEP_FULL, nLower + 1)
    addRefRow(glyph, NAME_HSTICK, STICK_2ND_STACK, STICK_STEP_HALF, 0, STICK_STEP_FULL, nLower)
    return fixupProgrammaticGlyph(glyph)

# return always True for convenience
def createRowChar(font, code, name, refName, stepX, stepY, count):
    glyph = newGlyph(font, code, name)
    addRefRow(glyph, refName, 0, 0, stepX, stepY, count)
    return fixupProgrammaticGlyph(glyph)

# return always True for convenience
def createMatrixChar(font, code, name, refName, stepX, stepY, nx, ny):
    glyph = newGlyph(font, code, name)
    for i in range(ny):
        y = i * stepY
        addRefRow(glyph, refName, 0, y, stepX, 0, nx)
    return fixupProgrammaticGlyph(glyph)

# Creates matrix 3×3
# return always True for convenience
def createNineChar(font, code, name, refName, stepX, stepY):
    return createMatrixChar(font, code, name, refName, stepX, stepY, 3, 3)

# creates a programmatic char: even two-storey sticks
# returns always True for convenience
def createEvenSticks(font, code, name, nHalf):
    return createMatrixChar(font, code, name, NAME_STICK,
            STICK_STEP_FULL, STICK_2ND_FLOOR, nHalf, 2)

# creates a programmatic char: even two-storey sticks
# returns always True for convenience
def createEvenHsticks(font, code, name, nHalf):
    return createMatrixChar(font, code, name, NAME_HSTICK,
            STICK_2ND_STACK, STICK_STEP_FULL, 2, nHalf)

# creates a programmatic char: just a row of sticks
# returns always True for convenience
def createStickRow(font, code, name, count):
    return createRowChar(font, code, name, NAME_STICK,
            STICK_STEP_FULL, 0, count)

# creates a programmatic char: row of horz even two-storey sticks
# returns always True for convenience
def createHstickCol(font, code, name, count):
    return createRowChar(font, code, name, NAME_HSTICK,
            0, STICK_STEP_FULL, count)

# Creates a programmatic char
# Reasons:
# • Counting marks: want consistent hinting of every mark, all inconsistencies in gaps
def createProgrammaticChar(font, code):
    if (code < 0x133FB) or (code > 0x1340C):   # fast check
        return False
    if code == 0x133FB:
        return createStickRow(font, code, "Stick.2", 2)
    if code == 0x133FC:
        return createStickRow(font, code, "Stick.3", 3)
    if code == 0x133FD:
        return createStickRow(font, code, "Stick.4", 4)
    if code == 0x133FE:
        return createOddSticks(font, code, "Stick.5", 2)
    if code == 0x133FF:
        return createEvenSticks(font, code, "Stick.6", 3)
    if code == 0x13400:
        return createOddSticks(font, code, "Stick.7", 3)
    if code == 0x13401:
        return createEvenSticks(font, code, "Stick.8", 4)
    if code == 0x13402:  # 9 is a special case: lay rows as you want, but columns must be identical
        return createRowChar(font, code, "Stick.9", "Part.Stick.9",
                        STICK_STEP_FULL, 0, 3)
    if code == 0x13403:
        return createStickRow(font, code, "Stick.5a", 5)
    if code == 0x13405:
        return createHstickCol(font, code, "Stick.2h", 2)
    if code == 0x13406:
        return createHstickCol(font, code, "Stick.3h", 3)
    if code == 0x13407:
        return createHstickCol(font, code, "Stick.4h", 4)
    if code == 0x13408:
        return createOddHsticks(font, code, "Stick.5h", 2)
    if code == 0x13409:
        return createEvenHsticks(font, code, "Stick.6h", 3)
    if code == 0x1340A:
        return createOddHsticks(font, code, "Stick.7h", 3)
    if code == 0x1340B:
        return createEvenHsticks(font, code, "Stick.8h", 3)
    if code == 0x1340C:
        return createNineChar(font, code, "Stick.9h", NAME_HSTICK,
                        STICK_2ND_STACK, STICK_STEP_FULL)
    return False

# import hieroglyphs
def loadUnikemet():
    file = open('Unisesh.txt', 'r')
    nCps = 0
    sOldCp = ''
    hasSeshGlyph = True
    for line0 in file:
        line = line0.strip()
        if (line != '') and (not line.startswith('#')):
            cols = line.split('\t')
            if (len(cols) >= 3):
                sCp = cols[0]
                sCommand = cols[1]
                sValue = cols[2]
                if sCp.startswith('U+'):
                    if sCp != sOldCp:
                        if (sOldCp != '') and not hasSeshGlyph:
                            sHex = sOldCp[2:]
                            code = int(sHex, base=16)
                            if createProgrammaticChar(font, code):
                                pass  # do nothing, we created it programmatically
                            elif (isCpGood(code)):
                                extensionName = "svg-ex/{}.svg".format(sHex)
                                svgName = "svg-my/{}.svg".format(sHex)
                                if os.path.isfile(svgName):
                                    checkLowPriority(extensionName)
                                    loadMyGlyph(font, sHex, code, svgName)
                                elif os.path.isfile(extensionName):
                                    loadMyGlyph(font, sHex, code, extensionName)
                        hasSeshGlyph = False
                    sOldCp = sCp
                    if sCommand == 'kEH_JSesh':
                        sHex = sCp[2:]
                        code = int(sHex, base=16)
                        if createProgrammaticChar(font, code):
                            pass # do nothing, we created it programmatically
                        elif (isCpGood(code)):
                            hasSeshGlyph = True
                            isKnownBadGlyph = (code in BAD_JSESH_KEYS) and (BAD_JSESH_HIEROS[code] == sValue)
                                  # both Unicode and fname, for troubleshooting
                            glyphName = "u{}_{}".format(sHex.upper(), sValue)
                            svgName = "svg/{}.svg".format(sValue)
                            svgRemadeName = "svg-remade/{}.svg".format(sValue)
                            cacheName = "cache/{}.svg".format(sValue)
                            extensionName = "svg-ex/{}.svg".format(sHex)
                            reallyMyName = "svg-my/{}.svg".format(sHex)
                            # Load?
                            isLoaded = True
                            if os.path.isfile(reallyMyName):
                                checkLowPriority(extensionName)
                                checkLowPriority(svgRemadeName)
                                checkAutoPriority(cacheName)
                                loadMyGlyph(font, sHex, code, reallyMyName)
                            elif os.path.isfile(extensionName):
                                checkLowPriority(svgRemadeName)
                                checkAutoPriority(cacheName)
                                loadMyGlyph(font, sHex, code, extensionName)
                            elif os.path.isfile(svgRemadeName):
                                glyph = newGlyph(font, code, glyphName)
                                svgHeight = getSvgHeight(svgRemadeName, 'Cannot find remade SVG')
                                checkAutoPriority(cacheName)
                                loadGlyph(glyph, code, svgRemadeName, svgHeight, True)
                            elif os.path.isfile(cacheName) and not isKnownBadGlyph:
                                # Cached glyph: already ran software
                                glyph = newGlyph(font, code, glyphName)
                                svgHeight = getSvgHeight(cacheName, 'Cannot find cached SVG')
                                loadGlyph(glyph, code, cacheName, svgHeight, True)
                            elif not isKnownBadGlyph:
                                # Unknown glyph
                                glyph = newGlyph(font, code, glyphName)
                                isGood = False
                                svgHeight = getSvgHeight(svgName, None)
                                if svgHeight != NO_SVG:
                                    isGood = loadGlyph(glyph, code, svgName, svgHeight, False)
                                if not isGood:
                                    # Run Inkscape
                                    log.write("NOTE: Forced to run Inkscape on {}.\n".format(glyphName))
                                    if svgHeight > 200:
                                        # leave
                                        cmdline = '"{}" --actions=select-all;path-union;fit-canvas-to-selection --export-filename={} {}'
                                        os.system(cmdline.format(INKSCAPE, cacheName, svgName))
                                    else:
                                        # enlarge
                                        cmdline = '"{}" --actions=select-all;transform-scale:40;path-union;fit-canvas-to-selection --export-filename={} {}'
                                        os.system(cmdline.format(INKSCAPE, cacheName, svgName))
                                    glyph.clear()
                                    svgHeight = getSvgHeight(cacheName, 'Inkscape did not create SVG')
                                    loadGlyph(glyph, code, cacheName, svgHeight, True)
                            else:
                                isLoaded = False
                            if isLoaded:
                                nCps += 1
                                if nCps >= 5000:
                                    return

loadUnikemet()

log.write("Generating font\n")
font.generate(TEMPFILENAME)

# Run external hinter
CMDLINE = '{} --stem-width-mode=sss --symbol {} {}'
os.system(CMDLINE.format(HINTER, TEMPFILENAME, OUTFILENAME))

log.write("OK\n")
log.close()
