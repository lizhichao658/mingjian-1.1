"""Read selected declarations without retaining IDs, raw XMP or vendor metadata."""
import json
from xml.etree import ElementTree as ET

LABELS={'1':'生成合成','2':'可能生成合成','3':'疑似生成合成'}
IPTC='{http://iptc.org/std/Iptc4xmpExt/2008-02-29/}DigitalSourceType'
TYPES={'trainedAlgorithmicMedia':'AI 生成','compositeWithTrainedAlgorithmicMedia':'使用生成式 AI 编辑'}

def unique(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):raise ValueError()
    return obj

def declarations(im):
    found=[]
    def add(value):
        if value not in found:found.append(value)
    def aigc(text,field):
        if not isinstance(text,(bytes,str)) or len(text)>65536:return
        try:
            data=json.loads(text,object_pairs_hook=unique)
            label=data['AIGC']['Label']
            if type(label) in (str,int) and str(label) in LABELS:
                add(field+' · AIGC Label '+str(label)+'（'+LABELS[str(label)]+'）')
        except (ValueError,TypeError,KeyError,RecursionError):pass
    def check(key,value):
        if not isinstance(value,str):return
        if 'AIGC' in key.split('}')[-1]:aigc(value,'XMP')
        if key==IPTC:
            for scheme in ('https','http'):
                prefix=scheme+'://cv.iptc.org/newscodes/digitalsourcetype/'
                if value.startswith(prefix) and value[len(prefix):] in TYPES:
                    add('XMP · IPTC 声明'+TYPES[value[len(prefix):]])
    fields=im.text if im.format=='PNG' else im.info
    for name,value in fields.items():
        if 'AIGC' in name:aigc(value,im.format)
    if im.format=='JPEG':aigc(im.info.get('comment'),'JPEG 注释')
    raw=im.info.get('xmp') or fields.get('XML:com.adobe.xmp')
    if raw and len(raw)<=262144:
        try:
            xml=raw.decode('utf-8') if isinstance(raw,bytes) else raw
            if '<!' not in xml and '\x00' not in xml:
                for node in ET.fromstring(xml).iter():
                    check(node.tag,node.text or node.get('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}resource'))
                    for k,v in node.attrib.items():check(k,v)
        except (ET.ParseError,ValueError,LookupError):pass
    return found
