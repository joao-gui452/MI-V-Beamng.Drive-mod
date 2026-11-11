"""Read the game's SJSON dialect (comments, optional/trailing commas)."""
import re, json
TOKEN = re.compile(r'\s+|//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|[{}\[\]:,]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|true|false|null')
def loads(text):
    tokens=[]; end=0
    for m in TOKEN.finditer(text):
        if text[end:m.start()].strip(): raise ValueError('Invalid token: '+text[end:m.start()])
        end=m.end(); t=m.group()
        if t.isspace() or t.startswith('//') or t.startswith('/*') or t==',': continue
        tokens.append(t)
    if text[end:].strip(): raise ValueError('Invalid ending')
    pos=0
    def value():
        nonlocal pos
        t=tokens[pos]; pos+=1
        if t=='{':
            d={}
            while tokens[pos]!='}':
                k=json.loads(tokens[pos]); pos+=1
                assert tokens[pos]==':'; pos+=1
                d[k]=value()
            pos+=1; return d
        if t=='[':
            a=[]
            while tokens[pos]!=']': a.append(value())
            pos+=1; return a
        return json.loads(t)
    result=value(); assert pos==len(tokens)
    return result
