#!/usr/bin/python3

import zipfile
import sys
import os
import hashlib
import json
from pathlib import Path

from jinja2 import Template


zip_path = sys.argv[1]
zip_name = os.path.split(zip_path)[-1]
zip_dir = os.path.dirname(zip_path)

info_name = zip_name[6:-4] + ".info"
info_path = os.path.join(zip_dir, info_name)

if ".zip" not in zip_name:
    print("argument must be the zipped image")
    sys.exit(1)

# Update tracker list from https://newtrackon.com
trackers = [
    "udp://open.stealth.si:80/announce",
    "http://tracker.renfei.net:8080/announce",
    "udp://tracker.wildkat.net:6969/announce",
    # "http://tracker.bt4g.com:2095/announce",
    # "https://shahidrazi.online:443/announce",
    # "udp://ns575949.ip-51-222-82.net:6969/announce",
    # "udp://tracker.torrent.eu.org:451/announce",
    # "udp://exodus.desync.com:6969/announce",
    # "http://tracker.files.fm:6969/announce",
    # "udp://psyco.fr:6969/announce",
    # "udp://tracker.btsync.gq:233/announce",
    #     "udp://opentor.org:2710/announce",
    #     'https://tracker.nanoha.org:443/announce',
    # these two came back up
    #    'udp://tracker.coppersurfer.tk:6969/announce',
    #    'udp://tracker.opentrackr.org:1337/announce',
    # old trackers - have been seen offline
    #    'https://tracker.publictorrent.net:443/announce',
    #    'http://torrent.nwps.ws:80/announce',
    #    'udp://thetracker.org:80/announce',
    #    'udp://tracker.vanitycore.co:6969/announce',
    #    'http://retracker.telecom.by:80/announce',
    #    'http://share.camoe.cn:8080/announce',
    #    'https://1.track.ga:443/announce',
    #    'https://open.acgnxtracker.com:443/announce',
    #    'http://tracker.electro-torrent.pl:80/announce',
]


mag = [
    (1000000000.0, "G"),
    (1000000.0, "M"),
    (1000.0, "K"),
]

fmt = [
    (1000, ".0f"),
    (9.9, ".1f"),
]


def numsum(num, base2=True):

    if base2:
        num = num / 1024.0 * 1000

    letter = ""
    for lim, sym in mag:
        if num >= lim:
            num /= lim
            letter = sym

    formatstr = ""
    for lim, fmtstr in fmt:
        if num < lim:
            formatstr = fmtstr

    derived_format = "{{0:{1}}} {2}".format(num, formatstr, letter)  # noqa
    result = derived_format.format(num, formatstr, letter)

    return result


sha = hashlib.sha1()
with open(zip_path, "rb") as fp:
    for chunk in iter(lambda: fp.read(1048576), b""):
        sha.update(chunk)

torrent_path = Path("./torrent")
if not torrent_path.exists():
    torrent_path.mkdir()

with open("./torrent/{}.sha1.txt".format(zip_name), "w") as fp:
    fp.write("{0} {1}".format(sha.hexdigest(), zip_name))

os.system("gpg -a --detach-sign {}".format(zip_path))
os.rename(zip_path + ".asc", "./torrent/" + zip_name + ".asc.txt")

cmd = "transmission-create -o ./torrent/{0}.torrent".format(zip_name)
for tracker in trackers:
    cmd += " -t " + tracker
cmd += " " + zip_path
os.system(cmd)

os.system(
    "transmission-show -m ./torrent/{0}.torrent >./torrent/{0}.magnet".format(
        zip_name
    )
)

imginfo = {}
if "Comitup64-lite.zip" in zip_name:
    imginfo["name"] = "Lite "
    imgname = "lite64"
    imginfo["latestname"] = "comitup64-lite"
    imginfo["bits"] = 64
elif "Comitup64.zip" in zip_name:
    imginfo["name"] = ""
    imgname = "full64"
    imginfo["latestname"] = "comitup64"
    imginfo["bits"] = 64
elif "Comitup32-lite.zip" in zip_name:
    imginfo["name"] = "Lite "
    imgname = "lite32"
    imginfo["latestname"] = "comitup32-lite"
    imginfo["bits"] = 32

latestpath = "latest/{}-img-latest.html".format(imginfo["latestname"])

imginfo["filename"] = zip_name
zf = zipfile.ZipFile(zip_path)
imginfo["uncompressed"] = zf.infolist()[0].file_size
zf.close()
imginfo["compressed"] = os.stat(zip_path).st_size
imginfo["uncompressedstr"] = numsum(imginfo["uncompressed"])
imginfo["compressedstr"] = numsum(imginfo["compressed"])
imginfo["magnet"] = open("./torrent/{}.magnet".format(zip_name), "r").read()
imginfo["infoname"] = info_name


with open("imgs.json", "r") as fp:
    imgsinfo = json.load(fp)

imgsinfo[imgname] = imginfo

with open("imgs.json", "w") as fp:
    json.dump(imgsinfo, fp, indent=4, sort_keys=True)

template = Template(open("_templates/latest-img.tmpl").read())
output = template.render(img=zip_name)
with open(latestpath, "w") as fp:
    fp.write(output)

os.system(
    "otto add {} {} ./torrent/{}.torrent".format(zip_path, info_path, zip_name)
)

os.system("cp {} ~/Downloads".format(zip_path))
os.system("transmission-remote -a ./torrent/{}.torrent".format(zip_name))

os.system("./makesite")
