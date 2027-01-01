# Flughafenliste aus OurAirports (gemeinfrei): echte Bahnenden, Breiten, Höhen
import csv,json
D='/home/claude/raw/de/oa/'
W=[('EDDB','Berlin Brandenburg','Berlin / Brandenburg','bb','24R'),('EDDS','Stuttgart','Baden-Württemberg','bw','25'),('EDDM','München','Bayern','by','26R'),('EDDN','Nürnberg','Bayern','by','28'),('EDDW','Bremen','Bremen','hb,ni','26'),('EDDH','Hamburg','Hamburg','hh,sh','23'),('EDDF','Frankfurt','Hessen','he,rp','25C'),('ETNL','Rostock-Laage','Mecklenburg-Vorpommern','mv','27'),('EDDV','Hannover','Niedersachsen','ni','27R'),('EDDL','Düsseldorf','Nordrhein-Westfalen','nw','23L'),('EDDK','Köln/Bonn','Nordrhein-Westfalen','nw,rp','31R'),('EDFH','Frankfurt-Hahn','Rheinland-Pfalz','rp','21'),('EDDR','Saarbrücken','Saarland','sl,rp','26'),('EDDP','Leipzig/Halle','Sachsen','sn,st','26R'),('EDDC','Dresden','Sachsen','sn','22'),('EDBC','Magdeburg/Cochstedt','Sachsen-Anhalt','st','25'),('EDHL','Lübeck','Schleswig-Holstein','sh,mv','25'),('EDDE','Erfurt-Weimar','Thüringen','th','27')]
R={}
for r in csv.DictReader(open(D+'runways.csv')):R.setdefault(r['airport_ident'],[]).append(r)
E={r['ident']:r for r in csv.DictReader(open(D+'airports.csv'))}
o=[]
for k,n,l,s,m in W:
    rs=[]
    for r in R[k]:
        if r['closed']=='1' or r['surface'] in('GRS','GRASS','TURF') or not r['he_latitude_deg'] or not r['le_latitude_deg'] or float(r['length_ft'] or 0)<2000:continue
        f=lambda q:float(r[q] or 0)
        rs.append([r['le_ident'],r['he_ident'],*[round(f(a),6) for a in('le_latitude_deg','le_longitude_deg','he_latitude_deg','he_longitude_deg')],round(f('width_ft')*.3048,1),round(f('le_displaced_threshold_ft')*.3048),round(f('he_displaced_threshold_ft')*.3048),round((f('le_elevation_ft') or float(E[k]['elevation_ft']))*.3048,1),round((f('he_elevation_ft') or float(E[k]['elevation_ft']))*.3048,1),1 if r['surface'][:3].lower()=='con' else 0])
    assert any(m in q[:2] for q in rs),(k,m,rs)
    rs.sort(key=lambda q:m not in q[:2]);o.append([k,n,l,s,m,rs])
open('/home/claude/sim/airports.js','w').write("'use strict';\n// Deutsche Flughäfen: Kennung, Name, Land, Luftbildquellen, Landebahn, Bahnen [Kennungen, Anfang, Ende, Breite, versetzte Schwellen, Höhen, Beton]. Quelle: OurAirports (gemeinfrei)\nconst APD="+json.dumps(o,ensure_ascii=False,separators=(',',':'))+";\n"+open("/home/claude/conv/apts_tail.js").read())
print(len(o),[(a[0],len(a[5])) for a in o])
