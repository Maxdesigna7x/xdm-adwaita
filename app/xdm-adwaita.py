#!/usr/bin/python3
"""GTK front end for the installed XDM 9.0.13 engine."""
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw, Gtk, Gdk, Pango, Gio
from urllib.parse import urlsplit


CSS = b"""
.vpage {padding: 18px 20px;}
.vfoot {padding: 11px 16px; background: var(--sidebar-bg-color); border-top: 1px solid alpha(currentColor,.1);}
.vfoot button {border-radius: 24px; padding: 5px 18px;}
.vtab {background:transparent; padding:4px 13px; border-radius:18px;}
.vtab:hover {background:alpha(currentColor,.06);}
.vtab:checked {background:alpha(var(--accent-bg-color),.2); color:var(--accent-color);}
.vbadge {color:var(--accent-color); background:alpha(var(--accent-bg-color),.16); border-radius:14px; padding:12px;}
.vtype {border-radius:6px; background:alpha(currentColor,.09); padding:3px 7px; font-size:8.5pt; font-weight:700;}
.vformat {border-radius:10px; padding:4px;}
.vformat row {padding: 8px 9px; border-radius:8px;}
.vformat row:hover {background:alpha(currentColor,.06);}
.vformat row:selected {background:alpha(var(--accent-bg-color),.24); color:var(--window-fg-color);}
.vformat row:selected .vtype {color:var(--accent-color); background:alpha(var(--accent-bg-color),.15);}
.vunits {font-feature-settings:"tnum"; font-size:9.5pt;}
.vtools {padding:6px 9px;}
.vform row {min-height:44px;}
.vform row.entry {min-height:48px;}
.valert {padding:6px 15px; background:alpha(var(--accent-bg-color),.12);}
.vsmall {font-size:9pt;}

.navigation-sidebar row {min-height: 32px; padding: 2px 9px;}
.boxed-list row {min-height: 42px;}
.segment-track {color:var(--accent-bg-color);}
.slot, .slot-title {padding:7px 14px; font-feature-settings:"tnum";}
.slot-title {font-size:9pt; font-weight:600; background:alpha(currentColor,.055);}
.slot + .slot {border-top:1px solid alpha(currentColor,.07);}
.prefs-page {padding: 20px 24px 26px;}
.prefs-nav row {min-height: 34px; padding: 1px 10px;}
.prefs-footer {padding: 10px 18px; border-top: 1px solid alpha(currentColor,.1); background: var(--sidebar-bg-color);}
.prefs-footer button {min-width: 75px; border-radius: 22px;}
.browser-card {padding: 15px 14px 10px;}
.browser-tile {padding: 11px 3px;}
.pref-area {padding: 10px 15px 16px;}
.pref-input {border-radius: 9px; border: 1px solid alpha(currentColor,.12);}
.pref-input textview, .pref-input text {background:var(--window-bg-color);}
window {font-size: 10pt;}
window.background {background-color: var(--window-bg-color);}
.rows, .download-view {background-color: var(--view-bg-color);}
headerbar:backdrop {background: var(--headerbar-backdrop-color);}
.side:backdrop,.tools:backdrop {background: var(--sidebar-backdrop-color);}
.nav button.chosen, .navigation-sidebar row:selected {background: alpha(var(--accent-bg-color),.28);}
.nav button.chosen:hover, .navigation-sidebar row:selected:hover {background: alpha(var(--accent-bg-color),.38);}
@media (prefers-color-scheme: dark) {
  .nav .dot {color: #bcbcbc;}
  .entrycard .tile {background: #484848; color: #efefef;}
  .entrycard {background: var(--card-bg-color);}
}
headerbar {background: var(--headerbar-bg-color); border-bottom: 1px solid alpha(currentColor,.12);}
headerbar .title {font-size: 11pt;}
.side,.tools {background: var(--sidebar-bg-color);}
.side {border-right: 1px solid alpha(currentColor,.13);}
.tools {padding: 9px 13px; border-bottom: 1px solid alpha(currentColor,.13);}
.tools button {min-height: 29px; padding: 0 9px; font-weight: bold;}
.tools .round {border-radius: 22px;}
.group {font-size: 8pt; font-weight: 600; opacity:.62; margin:13px 8px 5px;}
.nav {padding: 4px 8px 0;}
.nav button {padding: 0 8px; min-height: 34px; font-weight: normal;}

.count {border-radius: 20px; min-width: 20px; min-height: 20px; background:alpha(currentColor,.075); font-size:8.5pt;}
.dot {font-size: 10pt;}
.rows {padding:16px;}
.entrycard {padding:10px 12px; border-radius:11px;}
.file {font-size: 11pt;}
.meta {font-size: 9pt; opacity:.68;}
.tile {border-radius: 32px; min-width:34px; min-height:34px;}
.linked button {min-width: 30px; min-height:30px; padding:0;}
"""
TYPES=['All Types','Documents','Compressed','Music','Video','Programs']
COLORS=['#ee93ac','#58c58b','#89a4ef','#f9b862','#bd9af4','#5dcfd0']
ICONS=['text-x-generic','x-office-document','package-x-generic','audio-x-generic','video-x-generic','application-x-executable']
from gi.repository import GLib
from pathlib import Path
import math,sys,base64,threading,subprocess,datetime
def encode(text):return base64.b64encode(text.encode()).decode()
def decode(text):return base64.b64decode(text).decode(errors='replace')
def size(value):
    if value<0:return '—'
    for unit in ['B','KiB','MiB','GiB','TiB']:
        if value<1024:return f'{value:.1f} {unit}' if unit!='B' else f'{value} B'
        value/=1024
    return f'{value:.1f} PiB'
class Record:
    def __init__(self,text):
        key,status,p,down,total,speed,eta,date,cat,kind,name=text.split(' ',10)
        self.id,self.status,self.kind=key,status,kind
        self.done=status=='FINISHED'
        self.stopped=status in ('PAUSED','ERROR')
        self.fraction=min(1,max(0,int(p)/100))
        self.downloaded,self.size,self.speed,self.eta,self.date=map(int,(down,total,speed,eta,date))
        self.name=decode(name)
        self.lower=self.name.casefold()
        self.cat_id=cat
        self.category={'CAT_DOCUMENTS':1,'CAT_COMPRESSED':2,'CAT_MUSIC':3,'CAT_VIDEOS':4,'CAT_PROGRAMS':5}.get(cat,0)
        if not self.category:
            ext=Path(self.lower).suffix
            self.category=next((i for i,group in enumerate(['','.pdf .docx .txt .odt','.zip .rar .7z .gz','.mp3 .wav .flac','.mp4 .webm .mkv','.exe .deb .rpm .appimage']) if ext in group.split()),0)
    def sync_http(self,snapshot):
        # XDM publishes its smoothed percentage separately from the byte map.
        # Keep the byte count and percentage on the same tick as the colored spans.
        total,_,ranges,_=snapshot
        if self.kind=='Http' and self.status=='DOWNLOADING' and total>0 and total==self.size:
            self.downloaded=min(total,sum(b-a for a,b in ranges))
            self.fraction=self.downloaded/total
    def description(self):
        if self.done:return datetime.datetime.fromtimestamp(self.date/1000).strftime('%b %d')+'  ·  '+size(self.size)
        text=self.status.title()+'  ·  '+size(self.downloaded)+' / '+(size(self.size) if self.size>0 else '—')
        if self.speed>0:text+='  ·  '+size(self.speed)+'/s'
        if self.eta>0:text+='  ·  '+str(datetime.timedelta(seconds=self.eta))+' left'
        return text
def box(vertical=False,gap=0,style=None):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                   spacing=gap,css_classes=[style] if style else [])
def button(icon,title,fn,*styles):
    b=Gtk.Button(tooltip_text=title,css_classes=list(styles),valign=Gtk.Align.CENTER)
    if icon and 'only' in styles:
        b.set_icon_name(icon+'-symbolic')
    elif icon:
        b.set_child(Adw.ButtonContent(icon_name=icon+'-symbolic',label=title))
    else:
        b.set_label(title)
    b.connect('clicked',lambda *_:fn())
    return b

from gi.repository import Gsk, Graphene, GObject

class SegmentBar(Gtk.Widget):
    """Map XDM's absolute ranges onto a single track, including gaps."""
    def __init__(self,height):
        super().__init__(height_request=height,hexpand=True,css_classes=['segment-track'])
        self.spans=()
        self.set_accessible_role(Gtk.AccessibleRole.PROGRESS_BAR)
    def update(self,r,snapshot):
        total,_,ranges,_=snapshot
        if total>0 and r.status not in ('ASSEMBLING','MOVING'):
            spans=tuple((a/total,b/total) for a,b in ranges)
        else:
            spans=((0,r.fraction),)
        if spans!=self.spans:
            self.spans=spans
            self.queue_draw()
        self.update_property([Gtk.AccessibleProperty.LABEL],[f'{r.name} · {r.fraction:.0%}'])
    def do_snapshot(self,snap):
        w,h=self.get_width(),self.get_height()
        if not w or not h:return
        rect=Graphene.Rect().init(0,0,w,h)
        clip=Gsk.RoundedRect()
        clip.init_from_rect(rect,h/2)
        snap.push_rounded_clip(clip)
        shade=Gdk.RGBA()
        shade.parse('rgba(255,255,255,0.14)' if Adw.StyleManager.get_default().get_dark() else 'rgba(0,0,0,0.13)')
        snap.append_color(shade,rect)
        accent=self.get_color()
        for a,b in self.spans:
            if b<=a:continue
            x=int(w*a)
            end=math.ceil(w*b)
            snap.append_color(accent,Graphene.Rect().init(x,0,max(1,end-x),h))
        snap.pop()

EMPTY=(0,0,(),())
class Connections(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        self.rows=[]
        self.title=Gtk.Label(xalign=0,hexpand=True,css_classes=['heading'])
        self.count=Gtk.Label(css_classes=['dim-label'])
        self.arrow=Gtk.Image()
        line=box(gap=8)
        for c in (self.arrow,self.title,self.count):line.append(c)
        self.toggle=Gtk.ToggleButton(child=line,active=True,css_classes=['flat'])
        self.append(self.toggle)
        self.panel=box(True,style='card')
        self.panel.append(self.make_line('#','Status','Downloaded',True))
        self.listbox=box(True)
        self.scroll=Gtk.ScrolledWindow(child=self.listbox,hscrollbar_policy=Gtk.PolicyType.NEVER,
                    propagate_natural_height=True,max_content_height=178)
        self.panel.append(self.scroll)
        self.append(self.panel)
        self.toggle.connect('toggled',self.expand)
        self.expand(self.toggle)
    def expand(self,b):
        self.panel.set_visible(b.get_active())
        self.arrow.set_from_icon_name('pan-down-symbolic' if b.get_active() else 'pan-end-symbolic')
    def make_line(self,no,state,value,heading=False):
        row=box(gap=12,style='slot-title' if heading else 'slot')
        num=Gtk.Label(label=no,width_chars=3,xalign=.5,css_classes=['dim-label'])
        label=Gtk.Label(label=state,xalign=0,hexpand=True)
        amount=Gtk.Label(label=value,xalign=1)
        for c in (num,label,amount):row.append(c)
        if not heading:self.rows.append((row,label,amount))
        return row
    def update(self,r,snapshot):
        _,count,_,slots=snapshot
        self.set_visible(bool(slots or count))
        self.title.set_text(f'{len(slots)} connection'+('' if len(slots)==1 else 's'))
        self.count.set_text((f'{count} segment'+('' if count==1 else 's')) if count else '')
        self.toggle.set_sensitive(bool(slots))
        self.panel.set_visible(bool(slots) and self.toggle.get_active())
        while len(self.rows)>len(slots):self.listbox.remove(self.rows.pop()[0])
        for i,(status,n) in enumerate(slots):
            if i>=len(self.rows):self.listbox.append(self.make_line(str(i+1),'',''))
            _,label,amount=self.rows[i]
            if status in ('Ready','Downloading') and r.stopped:status='Paused' if r.status=='PAUSED' else 'Failed'
            label.set_text({'Ready':'Connecting','Finished':'Completed'}.get(status,status))
            label.set_css_classes(['accent'] if status=='Downloading' else ['error'] if status=='Failed' else [])
            amount.set_text(size(n))
            amount.set_tooltip_text(f'{n:,} bytes')

# Identifiers map to the existing XDM settings controls, never a second configuration file.
PAGES=[
 ('General','preferences-system',[
  ('Behavior','tglShowDwnPrg Show progress window|tglStartAutoDwn Start downloads immediately|tglOverwrite Overwrite existing files'),
  ('Completion','optOnComplete Notify me with|tglPlaySound Play a sound'),
  ('Appearance','optTheme Theme|cmbUiScale Interface size|optListMode Download list|cmbLang Language')]),
 ('Downloads','folder-download',[
  ('Speed','tglSpeedLimiter Limit download speed|spnSpeedLimiter Maximum speed (KB/s)|spnMaxConn Simultaneous downloads'),
  ('Connection','spnSplit Connections per download|cmbRetry Retries on failure')]),
 ('Folders','folder',[
  ('Default locations','txtDwnDir Download folder|txtTmpDir Temporary folder|tglAutoCategorize Categorize browser downloads automatically')]),
 ('Browser','web-browser',[
  ('Supported browsers',''),
  ('File types','txtFileExt File types|txtVidExt Video types|cmbMinVidSize Minimum video size (MB)|tglDetectSubtitles Detect subtitle files'),
  ('Site exceptions','txtBlockedHosts Blocked sites|tglGetServerTime Use the server’s file timestamp')]),
 ('Network','network-wireless',[
  ('Proxy','optProxy Connection|txtProxyHost Host|spProxyPort Port|txtProxyUser Username|txtProxyPass Password'),
  ('Timeouts','spReadTimeout Read timeout (seconds)'),('Security','tglIgnoreCertErrors Ignore certificate errors')]),
 ('BitTorrent','network-transmit-receive',[
  ('Session','tglKeepSession Keep BitTorrent running while XDM is open'),
  ('Connection','tglFixedPort Use a fixed port|spnPort Port|tglPortMapping Forward port on router|tglDht Find peers through DHT|tglLsd Find peers on the local network|tglPex Find peers through peer exchange|cmbEncryption Encryption|cmbClient Client identity'),
  ('Trackers','tglAddTrackers Add trackers to new torrents|txtTrackers Trackers'),
  ('Speed','tglDownLimit Limit torrent downloads|spnDownLimit Download speed (KB/s)|tglUpLimit Limit torrent uploads|spnUpLimit Upload speed (KB/s)'),
  ('Seeding','tglSeed Keep seeding after completion|spnRatio Stop at ratio|spnMinutes Stop after (minutes)')]),
 ('Advanced','utilities-terminal',[
  ('System','tglRunOnStartup Launch at login|tglNoSleep Keep the computer awake|tglHalt Shut down when downloads finish|tglWayland Native Wayland|tglSwingChooser Always use the built-in file chooser|tglForceIpv4 Use IPv4 only'),
  ('Video detection','tglSkipDupManifests Skip repeated playlist requests|tglFfmpeg Use ffmpeg for muxing|txtFfmpeg Path to ffmpeg'),
  ('Antivirus','tglMarkDownloads Mark downloaded files as coming from the internet|tglVirusScan Scan downloads with an antivirus|txtVirusScan Antivirus executable|txtArgs Parameters')])]
HINTS={'txtFileExt':'Capture these file extensions from the browser.',
       'txtVidExt':'Recognize these video extensions in the browser.',
       'txtBlockedHosts':'Never capture downloads from these hosts.',
       'txtTrackers':'One tracker per line. Separate tiers with a blank line.',
       'txtProxyPass':'Leave unchanged to keep the current password.',
       'tglIgnoreCertErrors':'Disables certificate and hostname checks.',
       'optListMode':'Applies to the classic XDM window.',
       'cmbLang':'Applies to original XDM dialogs after restart.',
       'cmbUiScale':'Applies to original XDM dialogs after restart.',
       'tglWayland':'Takes effect after restarting XDM.'}

class Preferences(Adw.Window):
    def __init__(self,app,data):
        super().__init__(title='Settings',transient_for=app.win,modal=True,default_width=800,default_height=536)
        self.app=app
        self.committed=False
        self.controls={}
        self.readers={}
        self.initial={}
        self.spec={v.split(' ',1)[0]:v.split(' ')[1:] for v in data}
        self.defaults=dict(zip(['txtFileExt','txtVidExt','txtBlockedHosts'],map(decode,self.spec['defaults'])))
        self.set_icon_name('xdm-cloud-randy')
        main=box(True)
        self.set_content(main)
        header=Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label='Settings',css_classes=['title']))
        main.append(header)
        body=box()
        body.set_vexpand(True)
        main.append(body)
        self.nav=Gtk.ListBox(css_classes=['navigation-sidebar','prefs-nav'],selection_mode=Gtk.SelectionMode.SINGLE)
        side=Gtk.ScrolledWindow(width_request=188,hscrollbar_policy=Gtk.PolicyType.NEVER,css_classes=['side'],child=self.nav)
        body.append(side)
        right=box(True)
        right.set_hexpand(True)
        body.append(right)
        self.stack=Gtk.Stack(vexpand=True,hexpand=True)
        right.append(self.stack)
        for index,(title,icon,groups) in enumerate(PAGES):
            line=box(gap=11)
            line.append(Gtk.Image(icon_name=icon+'-symbolic',pixel_size=16))
            line.append(Gtk.Label(label=title,xalign=0))
            self.nav.append(line)
            page=box(True,16,'prefs-page')
            page.append(Gtk.Label(label=title,xalign=0,css_classes=['title-2']))
            for label,fields in groups:
                section=box(True,7)
                section.append(Gtk.Label(label=label,xalign=0,css_classes=['heading']))
                if fields:
                    rows=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list'])
                    for entry in fields.split('|'):
                        key,text=entry.split(' ',1)
                        row=self.control(key,text)
                        self.controls[key]=row
                        rows.append(row)
                    section.append(rows)
                else:section.append(self.browser_panel())
                page.append(section)
            extra={0:'Sound files and translation folder',2:'Manage categories and folder rules',6:'Commands after download and logs'}.get(index)
            if extra:
                row=button('go-next',extra+'…',lambda idx=index:self.apply(str(idx)),'flat')
                row.set_tooltip_text('Continue editing in the original XDM settings window')
                page.append(row)
            self.stack.add_named(Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,child=page),title)
        for parent,children in {'tglSpeedLimiter':'spnSpeedLimiter','tglFixedPort':'spnPort','tglAddTrackers':'txtTrackers',
              'tglDownLimit':'spnDownLimit','tglUpLimit':'spnUpLimit','tglSeed':'spnRatio spnMinutes',
              'tglFfmpeg':'txtFfmpeg','tglVirusScan':'txtVirusScan txtArgs'}.items():
            for key in children.split():
                self.controls[parent].bind_property('active',self.controls[key],'sensitive',GObject.BindingFlags.SYNC_CREATE)
        def proxy_state(row,*_):
            for key in ('txtProxyHost','spProxyPort','txtProxyUser','txtProxyPass'):
                self.controls[key].set_sensitive(row.get_selected()!=0)
        self.controls['optProxy'].connect('notify::selected',proxy_state)
        proxy_state(self.controls['optProxy'])
        footer=box(gap=8,style='prefs-footer')
        self.message=Gtk.Label(hexpand=True,xalign=0,wrap=True,css_classes=['error'])
        footer.append(self.message)
        footer.append(button(None,'Cancel',self.close,'flat'))
        self.save=button(None,'Save',lambda:self.apply('save'),'suggested-action')
        footer.append(self.save)
        right.append(footer)
        self.nav.connect('row-selected',self.navigate)
        self.nav.select_row(self.nav.get_row_at_index(getattr(app,'pref_page',0)))
        self.connect('close-request',self.on_close)
        esc=Gtk.EventControllerKey()
        esc.connect('key-pressed',lambda _,k,*a:(self.close() or True) if k==Gdk.KEY_Escape else False)
        self.add_controller(esc)
    def navigate(self,nav,row):
        if row:
            self.app.pref_page=row.get_index()
            self.stack.set_visible_child_name(PAGES[row.get_index()][0])
    def on_close(self,*_):
        if not self.committed:self.app.send('discard')
        self.app.preferences=None
        return False
    def apply(self,mode):
        updates=[]
        for key,read in self.readers.items():
            value=read()
            if value!=self.initial[key]:
                if key in ('txtDwnDir','txtTmpDir') and not Path(value).is_absolute():
                    self.message.set_text('Choose an absolute folder path.')
                    return
                updates.append(key+':'+encode(value))
        if mode=='save' and not updates:
            self.close()
            return
        self.save.set_sensitive(False)
        self.app.send(' '.join(['apply',mode]+updates))
    def control(self,key,title):
        kind,v,*args=self.spec[key]
        if kind=='switch':
            row=Adw.SwitchRow(title=title,active=v=='true',sensitive=args[0]=='true')
            read=lambda:str(row.get_active()).lower()
        elif kind=='choice':
            options=[decode(a) for a in args]
            row=Adw.ComboRow(title=title,model=Gtk.StringList.new(options),selected=max(0,int(v)))
            read=lambda:str(row.get_selected())
        elif kind=='spin':
            lo,hi,step=map(float,args)
            row=Adw.SpinRow.new_with_range(lo,hi,step)
            row.set_title(title)
            row.set_digits(1 if step<1 else 0)
            row.set_value(float(v))
            read=lambda:str(row.get_value()) if step<1 else str(round(row.get_value()))
        elif kind=='area':
            row=Gtk.ListBoxRow(activatable=False,selectable=False)
            wrap=box(True,6,'pref-area')
            line=box(gap=5)
            line.append(Gtk.Label(label=title,hexpand=True,xalign=0,css_classes=['heading']))
            edit=Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR,top_margin=8,bottom_margin=8,left_margin=9,right_margin=9)
            buf=edit.get_buffer()
            buf.set_text(decode(v))
            if key in self.defaults:
                line.append(button('edit-undo','Restore defaults',lambda:buf.set_text(self.defaults[key]),'flat','only'))
            wrap.append(line)
            wrap.append(Gtk.Label(label=HINTS[key],xalign=0,wrap=True,css_classes=['dim-label','meta']))
            scroller=Gtk.ScrolledWindow(min_content_height=83,hscrollbar_policy=Gtk.PolicyType.NEVER,child=edit,css_classes=['pref-input'])
            scroller.set_overflow(Gtk.Overflow.HIDDEN)
            wrap.append(scroller)
            row.set_child(wrap)
            read=lambda:buf.get_text(buf.get_start_iter(),buf.get_end_iter(),True)
        else:
            if kind=='password':
                row=Adw.PasswordEntryRow(title='Password · leave blank to keep')
                row.add_suffix(button('edit-clear','Clear saved password',lambda:(row.set_text(''),self.initial.update({key:'clear'}),row.set_title('Password · will be cleared')),'flat','only'))
            else:row=Adw.EntryRow(title=title,text=decode(v))
            if key in ('txtDwnDir','txtTmpDir','txtVirusScan','txtFfmpeg'):
                def choose():
                    picker=Gtk.FileDialog(title=title)
                    folder=key in ('txtDwnDir','txtTmpDir')
                    def complete(obj,res):
                        try:
                            f=obj.select_folder_finish(res) if folder else obj.open_finish(res)
                            if f.get_path():row.set_text(f.get_path())
                        except GLib.Error:pass
                    (picker.select_folder if folder else picker.open)(self,None,complete)
                row.add_suffix(button('folder-open','Browse',choose,'only','flat'))
            read=row.get_text
        if key in HINTS and isinstance(row,Adw.ActionRow):row.set_subtitle(HINTS[key])
        self.readers[key]=read
        self.initial[key]=read()
        return row
    def browser_panel(self):
        card=box(True,8,'card')
        card.add_css_class('browser-card')
        card.append(Gtk.Label(label='Install the XDM extension in the browsers you download from.',wrap=True,xalign=0,css_classes=['dim-label']))
        stack=Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        card.append(stack)
        tiles=box(gap=4)
        tiles.set_homogeneous(True)
        stack.add_named(tiles,'tiles')
        for i,label in enumerate(['Chrome','Firefox','Edge','Brave','Other']):
            image=Gdk.Texture.new_from_bytes(GLib.Bytes.new(base64.b64decode(self.spec['icons'][i])))
            line=box(True,8)
            line.append(Gtk.Image(paintable=image,pixel_size=36))
            line.append(Gtk.Label(label=label,css_classes=['heading']))
            tile=Gtk.Button(child=line,css_classes=['flat','browser-tile'],tooltip_text=label)
            tile.connect('clicked',lambda _,idx=i:self.app.send('browser '+str(idx)) if idx<4 else stack.set_visible_child_name('other'))
            tiles.append(tile)
        choices=[tuple(map(decode,p.split(':'))) for p in self.spec['other']]
        other=box(True,6)
        bar=box(gap=8)
        bar.append(button('go-previous','Back',lambda:stack.set_visible_child_name('tiles'),'flat','only'))
        bar.append(Gtk.Label(label='Open this link in',xalign=0,hexpand=True))
        picker=Gtk.DropDown.new_from_strings([name for name,_ in choices])
        bar.append(picker)
        other.append(bar)
        link=Gtk.Entry(editable=False,hexpand=True,text=choices[0][1])
        picker.connect('notify::selected',lambda *_:link.set_text(choices[picker.get_selected()][1]))
        field=box(gap=6)
        field.append(link)
        field.append(button('edit-copy','Copy link',lambda:self.get_clipboard().set(link.get_text()),'only'))
        other.append(field)
        stack.add_named(other,'other')
        self.browser_stack=stack
        self.browser_picker=picker
        self.browser_link=link
        return card

import html,re

class VideoWindow(Adw.ApplicationWindow):
    def __init__(self,app,url,args):
        super().__init__(title='Video download',application=app,default_width=602)
        self.app=app
        self.released=False
        self.user_name=False
        self.updating=False
        self.selected=0
        self.in_sub=False
        self.ready=False
        self.busy=False
        self.set_icon_name('xdm-cloud-randy')
        root=box(True)
        self.set_content(root)
        header=Adw.HeaderBar()
        self.back=button('go-previous','Back',self.go_back,'only','flat')
        self.back.set_visible(False)
        header.pack_start(self.back)
        root.append(header)
        self.banner=box(gap=8,style='valert')
        self.notice=Gtk.Label(hexpand=True,xalign=0,wrap=True,max_width_chars=45)
        self.banner.append(self.notice)
        self.update=button(None,'Update',lambda:self.send('update'),'suggested-action')
        self.banner.append(self.update)
        self.banner.append(button('window-close','Dismiss',lambda:self.send('dismiss'),'flat','only'))
        self.banner.set_visible(False)
        root.append(self.banner)
        self.pages=Gtk.Stack(vhomogeneous=False,hhomogeneous=False,vexpand=True,transition_type=Gtk.StackTransitionType.CROSSFADE)
        root.append(self.pages)
        self.entry_page(url,args)
        self.tools_page()
        self.result_page()
        loading=box(True,16,'vpage')
        loading.set_valign(Gtk.Align.CENTER)
        loading.set_size_request(-1,184)
        self.spinner=Gtk.Spinner(width_request=30,height_request=30,halign=Gtk.Align.CENTER,spinning=True)
        loading.append(self.spinner)
        self.status=Gtk.Label(label='Checking tools…',wrap=True,max_width_chars=60,justify=Gtk.Justification.CENTER,selectable=True)
        loading.append(self.status)
        self.retry=button(None,'Update yt-dlp and retry',lambda:self.send('retry'),'suggested-action')
        self.retry.set_halign(Gtk.Align.CENTER)
        self.retry.set_visible(False)
        loading.append(self.retry)
        self.pages.add_named(loading,'loading')
        foot=box(gap=8,style='vfoot')
        self.footnote=Gtk.Label(xalign=0,hexpand=True,ellipsize=Pango.EllipsizeMode.END,css_classes=['dim-label','vsmall'])
        foot.append(self.footnote)
        foot.append(button(None,'Cancel',self.close,'flat'))
        self.primary=button(None,'Get formats',self.act,'suggested-action')
        foot.append(self.primary)
        root.append(foot)
        self.switch('loading')
        self.back.set_visible(False)
        self.connect('close-request',self.closing)
        keys=Gtk.EventControllerKey()
        keys.connect('key-pressed',lambda _,k,*a:(self.close() or True) if k==Gdk.KEY_Escape else False)
        self.add_controller(keys)
    def send(self,text):self.app.send('video '+text)
    def closing(self,*_):
        if not self.released:self.send('close '+encode(self.args.get_text()))
        self.app.video=None
        return False
    def switch(self,page):
        old=self.pages.get_visible_child_name()
        self.pages.set_visible_child_name(page)
        self.back.set_visible(page=='formats' or (page=='loading' and self.ready))
        self.primary.set_visible(page!='loading')
        self.primary.set_label({'formats':'Download','tools':'Next'}.get(page,'Get formats'))
        self.footnote.set_text('')
        if page!=old:
            height=455+min(8,max(3,len(self.formats)))*37 if page=='formats' else 1
            self.set_default_size(746 if page=='formats' else 602,height)
            if page=='url':self.url.grab_focus()
        self.sensitivity()
    def sensitivity(self,*_):
        page=self.pages.get_visible_child_name()
        valid=self.ready and not self.busy
        if page=='url':valid=valid and bool(self.url.get_text().strip())
        if page=='formats':valid=valid and bool(self.name.get_text().strip()) and self.selected>=0 and (self.in_sub or any(row.get_visible() for row in self.entries))
        self.primary.set_sensitive(valid)
    def go_back(self):
        if not self.busy:self.send('back')
    def act(self):
        if not self.primary.get_sensitive():return
        page=self.pages.get_visible_child_name()
        if page=='tools':self.send('next')
        elif page=='url':
            link=self.url.get_text().strip()
            try:valid=urlsplit(link).scheme in ('http','https') and bool(urlsplit(link).hostname)
            except ValueError:valid=False
            if not valid:
                self.footnote.set_text('Enter a valid HTTP or HTTPS link.')
                self.url.grab_focus()
                return
            self.send('get '+encode(link)+' '+encode(self.args.get_text()))
            self.primary.set_sensitive(False)
        elif page=='formats':self.submit()
    def entry_page(self,url,args):
        page=box(True,16,'vpage')
        title=box(gap=13)
        title.append(Gtk.Image(icon_name='media-playback-start-symbolic',pixel_size=23,css_classes=['vbadge']))
        text=box(True,3)
        text.append(Gtk.Label(label='Video link',xalign=0,css_classes=['title-2']))
        text.append(Gtk.Label(label='Paste a link to see available video, audio and subtitles.',xalign=0,css_classes=['dim-label'],wrap=True))
        title.append(text)
        page.append(title)
        group=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list'])
        self.url=Adw.EntryRow(title='Page URL',text=url)
        self.url.add_suffix(button('edit-paste','Paste link',self.paste,'only','flat'))
        self.url.connect('changed',self.sensitivity)
        self.url.connect('entry-activated',lambda *_:self.act())
        group.append(self.url)
        extra=Adw.ExpanderRow(title='Extra yt-dlp arguments',expanded=bool(args))
        self.args=Adw.EntryRow(title='Arguments',text=args)
        self.args.connect('entry-activated',lambda *_:self.act())
        extra.add_row(self.args)
        group.append(extra)
        page.append(group)
        tools=box(gap=7,style='vtools')
        tools.add_css_class('card')
        tools.append(button('preferences-system','Tools',lambda:self.send('tools'),'flat'))
        self.versions=Gtk.Label(xalign=0,hexpand=True,css_classes=['dim-label','vsmall'],ellipsize=Pango.EllipsizeMode.END)
        tools.append(self.versions)
        self.check=button('view-refresh','Check for updates',lambda:self.send('check'),'flat')
        tools.append(self.check)
        page.append(tools)
        self.pages.add_named(page,'url')
    def paste(self):
        def finish(obj,res):
            try:
                link=(obj.read_text_finish(res) or '').strip()
                if link:
                    self.url.set_text(link)
                    self.act()
            except GLib.Error:pass
        self.get_clipboard().read_text_async(None,finish)
    def tools_page(self):
        page=box(True,14,'vpage')
        page.append(Gtk.Label(label='Video tools',xalign=0,css_classes=['title-2']))
        page.append(Gtk.Label(label='Choose an executable or install a copy managed by XDM.',xalign=0,wrap=True,css_classes=['dim-label']))
        self.paths=[]
        group=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list'])
        for i,title in enumerate(['yt-dlp','Deno']):
            row=Adw.EntryRow(title=title)
            row.add_suffix(button('folder-open','Browse',lambda n=i:self.browse(n),'only','flat'))
            row.add_suffix(button('object-select','Apply path',lambda n=i:self.set_path(n),'only','flat'))
            row.connect('entry-activated',lambda _,n=i:self.set_path(n))
            group.append(row)
            self.paths.append(row)
        page.append(group)
        line=box(gap=8)
        self.missing=button(None,'Install missing',lambda:self.send('missing'))
        self.all=button(None,'Install all',lambda:self.send('all'))
        line.append(self.missing);line.append(self.all)
        page.append(line)
        self.pages.add_named(page,'tools')
    def set_path(self,i):
        self.send(f'path {i} '+encode(self.paths[i].get_text().strip()))
    def browse(self,i=None):
        picker=Gtk.FileDialog(title='Choose a folder' if i is None else 'Choose an executable')
        def chosen(obj,res):
            try:
                file=obj.select_folder_finish(res) if i is None else obj.open_finish(res)
                if not file.get_path():return
                if i is None:self.folder.set_text(file.get_path())
                else:
                    self.paths[i].set_text(file.get_path())
                    self.set_path(i)
            except GLib.Error:pass
        if i is None:
            if Path(self.folder.get_text()).is_dir():picker.set_initial_folder(Gio.File.new_for_path(self.folder.get_text()))
            picker.select_folder(self,None,chosen)
        else:picker.open(self,None,chosen)
    def result_page(self):
        page=box(True,11,'vpage')
        self.title_text=Gtk.Label(xalign=0,ellipsize=Pango.EllipsizeMode.END,css_classes=['title-3'],max_width_chars=60)
        page.append(self.title_text)
        line=box(gap=8)
        self.tabs=[]
        for i,title in enumerate(('Video','Audio','Subtitles')):
            b=Gtk.ToggleButton(label=title,css_classes=['vtab'])
            if i:b.set_group(self.tabs[0])
            b.connect('toggled',lambda x,n=i:self.tab(n) if x.get_active() and not self.updating else None)
            self.tabs.append(b)
            line.append(b)
        line.append(Gtk.Box(hexpand=True))
        self.filter=Gtk.SearchEntry(placeholder_text='Filter formats',width_request=193)
        self.filter.connect('search-changed',lambda *_:self.filter_rows())
        line.append(self.filter)
        page.append(line)
        self.subtools=box(gap=16)
        self.auto=Gtk.CheckButton(label='Include auto-translations')
        self.auto.connect('toggled',lambda *_:self.filter_rows())
        self.srt=Gtk.CheckButton(label='Save as SRT')
        self.srt.connect('toggled',lambda b:self.send('srt '+str(b.get_active()).lower()) if not self.updating else None)
        self.subtools.append(self.auto);self.subtools.append(self.srt)
        self.subtools.set_visible(False)
        page.append(self.subtools)
        self.list=Gtk.ListBox(css_classes=['vformat'],selection_mode=Gtk.SelectionMode.SINGLE)
        self.list.connect('row-selected',self.pick)
        self.list.set_placeholder(Gtk.Label(label='No matches',css_classes=['dim-label'],margin_top=30))
        self.scroll=Gtk.ScrolledWindow(vexpand=True,min_content_height=152,child=self.list,hscrollbar_policy=Gtk.PolicyType.NEVER,css_classes=['card'])
        page.append(self.scroll)
        dest=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list','vform'])
        self.name=Adw.EntryRow(title='File name')
        self.name.connect('changed',self.edited)
        dest.append(self.name)
        self.category=Adw.ComboRow(title='Category')
        self.category.add_suffix(button('list-add','Add category',lambda:self.send('add'),'only','flat'))
        self.category.connect('notify::selected',self.change_category)
        dest.append(self.category)
        self.folder=Adw.EntryRow(title='Save to')
        self.history=Gtk.MenuButton(icon_name='pan-down-symbolic',tooltip_text='Recent folders',css_classes=['flat'],valign=Gtk.Align.CENTER)
        self.folder.add_suffix(self.history)
        self.folder.add_suffix(button('folder-open','Browse',self.browse,'only','flat'))
        dest.append(self.folder)
        self.segments=Adw.SpinRow.new_with_range(1,256,1)
        self.segments.set_title('Segments')
        dest.append(self.segments)
        page.append(dest)
        self.pages.add_named(page,'formats')
    def change_category(self,row,*_):
        if not self.updating and row.get_selected()<100000:self.send('category '+str(row.get_selected()))
    def edited(self,*_):
        if not self.updating:self.user_name=True
        self.sensitivity()
    def set_name(self,name):
        self.updating=True
        self.name.set_text(name)
        self.updating=False
    def tab(self,index):
        self.updating=True
        self.in_sub=index==2
        self.subtools.set_visible(self.in_sub)
        self.filter.set_text('')
        self.filter.set_placeholder_text('Find a language' if self.in_sub else 'Filter formats')
        self.list.remove_all()
        self.list.set_selection_mode(Gtk.SelectionMode.NONE if self.in_sub else Gtk.SelectionMode.SINGLE)
        self.entries=[]
        if self.in_sub:
            for i,code,name,kind,status in self.subs:
                line=box(gap=12)
                line.append(Gtk.Image(icon_name='media-view-subtitles-symbolic'))
                line.append(Gtk.Label(label=name,xalign=0,hexpand=True,ellipsize=Pango.EllipsizeMode.END))
                line.append(Gtk.Label(label=code+'  ·  '+kind.title(),css_classes=['dim-label','vsmall']))
                b=button(None,{'SAVED':'Saved','FAILED':'Retry','GONE':'Removed'}.get(status,'Download'),lambda n=i:self.submit(n))
                b.set_sensitive(status in ('NEW','FAILED'))
                line.append(b)
                self.add_line(line,i,name+' '+code,kind=='translated')
        else:
            for i,(label,audio,amount) in enumerate(self.formats):
                if audio!=bool(index):continue
                parts=label.split(' · ')
                line=box(gap=12)
                line.append(Gtk.Image(icon_name='audio-x-generic-symbolic' if audio else 'video-x-generic-symbolic',pixel_size=17))
                line.append(Gtk.Label(label=parts[0],xalign=0,width_chars=11,css_classes=['heading']))
                line.append(Gtk.Label(label=' · '.join(parts[1:-1]),hexpand=True,xalign=0,ellipsize=Pango.EllipsizeMode.END,css_classes=['dim-label']))
                line.append(Gtk.Label(label=parts[-1].upper(),css_classes=['vtype'],valign=Gtk.Align.CENTER))
                line.append(Gtk.Label(label=amount,xalign=1,width_chars=11,css_classes=['vunits']))
                line.append(Gtk.Image(icon_name='object-select-symbolic',opacity=0))
                self.add_line(line,i,label+' '+amount,False)
        self.updating=False
        self.filter_rows()
        self.scroll.get_vadjustment().set_value(0)
        if not self.in_sub:
            row=next((r for r in self.entries if r.idx==self.selected),self.entries[0] if self.entries else None)
            if row:self.list.select_row(row)
        self.primary.set_label('Download video' if self.in_sub and not self.formats[self.selected][1] else 'Download audio' if index==1 or self.in_sub else 'Download')
    def add_line(self,line,i,text,translated):
        row=Gtk.ListBoxRow(child=line)
        row.idx=i
        row.query=text.casefold()
        row.translated=translated
        self.entries.append(row)
        self.list.append(row)
    def filter_rows(self):
        if self.updating or not hasattr(self,'entries'):return
        q=self.filter.get_text().strip().casefold()
        for row in self.entries:row.set_visible(q in row.query and (not row.translated or self.auto.get_active() or bool(q)))
        if not self.in_sub:
            visible=[r for r in self.entries if r.get_visible()]
            if visible and self.list.get_selected_row() not in visible:self.list.select_row(visible[0])
            self.sensitivity()
    def pick(self,_,row):
        if self.updating or not row or self.in_sub:return
        for r in self.entries:r.get_child().get_last_child().set_opacity(1 if r==row else 0)
        if self.selected!=row.idx:
            self.selected=row.idx
            if self.user_name:
                ext=self.formats[self.selected][0].split(' · ')[-1]
                self.set_name(Path(self.name.get_text()).stem+'.'+ext)
            self.send('name '+str(row.idx))
        self.sensitivity()
    def submit(self,sub=None):
        file=self.name.get_text().strip()
        path=self.folder.get_text().strip()
        if not file or '/' in file or file in ('.','..') or not Path(path).is_absolute():
            self.footnote.set_text('Check the file name and destination.')
            return
        cmd='download' if sub is None else 'sub'
        self.send(f'{cmd} {self.selected} {encode(file)} {encode(path)} {int(self.segments.get_value())}'+('' if sub is None else f' {sub}'))
        self.lock(True)
        self.footnote.set_text('Preparing download…' if sub is None else 'Saving subtitles…')
    def lock(self,busy):
        self.busy=busy
        self.pages.set_sensitive(not busy)
        self.back.set_sensitive(not busy)
        self.sensitivity()
    def receive(self,kind,data):
        if kind=='VCLOSE':
            self.released=True
            self.close()
        elif kind=='VSTATE':
            page,ready,versions,check,notice,offer,retry,*more=data
            self.ready=ready=='true'
            self.check.set_sensitive(check=='true')
            self.versions.set_text(decode(versions))
            self.banner.set_visible(bool(notice))
            self.notice.set_text(decode(notice))
            self.update.set_visible(offer=='true')
            if page=='tools':
                msg,missing,alltools,*items=more
                if not versions and alltools=='false':return
                self.switch('tools')
                for i,row in enumerate(self.paths):
                    row.set_title(('yt-dlp','Deno')[i]+'  ·  '+(decode(items[2*i+1]) or 'Checking…'))
                    row.set_sensitive(alltools=='true')
                    if alltools=='true':row.set_text(decode(items[2*i]))
                self.missing.set_sensitive(missing=='true')
                self.all.set_sensitive(alltools=='true')
                self.footnote.set_text(decode(msg))
            elif page=='url':self.switch('url')
            elif more[0] in ('loading','error'):
                self.switch('loading')
                self.spinner.set_visible(more[0]=='loading')
                msg=html.unescape(re.sub('<[^>]+>',' ',decode(more[1]))).strip()
                self.status.set_text(msg[:520])
                self.status.set_tooltip_text(msg)
                self.retry.set_visible(retry=='true')
            elif more[0]=='ready':
                self.switch('formats')
                self.footnote.set_text('1 format' if len(self.formats)==1 else f'{len(self.formats)} formats')
        elif kind=='VFORMATS':
            title,file,count,*items=data
            self.title_text.set_text(decode(title))
            self.title_text.set_tooltip_text(decode(title))
            self.formats=[];self.subs=[]
            for entry in items:
                label,audio,amount,exact=entry.split()
                self.formats.append((decode(label),audio=='true','—' if amount=='null' else ('≈ ' if exact!='true' else '')+size(int(amount))))
            self.selected=0
            self.user_name=False
            self.set_name(decode(file))
            self.updating=True
            for i,b in enumerate(self.tabs):
                n=int(count) if i==2 else sum(audio==bool(i) for _,audio,_ in self.formats)
                b.set_label(('Video','Audio','Subtitles')[i]+f'  {n}')
                b.set_visible(bool(n))
                b.set_active(i==int(self.formats[0][1]))
            self.updating=False
            self.tab(int(self.formats[0][1]))
            self.seed_segments=True
        elif kind=='VSUB':
            srt,status,*items=data
            self.updating=True
            self.srt.set_active(srt=='true')
            self.updating=False
            self.subs=[]
            for item in items:
                i,code,name,k,st=item.split(' ')
                self.subs.append((int(i),decode(code),decode(name),k,st))
            if self.in_sub:
                q=self.filter.get_text()
                self.tab(2)
                self.filter.set_text(q)
                self.lock(False)
                self.footnote.set_text(decode(status))
        elif kind=='VDEST':
            idx,cats,directory,paths,num,lo,hi=data
            self.updating=True
            self.category.set_model(Gtk.StringList.new([decode(c) for c in cats.split(',')]))
            self.category.set_selected(int(idx))
            self.folder.set_text(decode(directory))
            if self.seed_segments:
                self.segments.set_adjustment(Gtk.Adjustment(value=int(num),lower=int(lo),upper=int(hi),step_increment=1,page_increment=4))
                self.seed_segments=False
            self.updating=False
            items=box(True)
            pop=Gtk.Popover(child=items)
            for i,p in enumerate(paths.split(',')):
                label=decode(p)
                def select(n=i,value=label):
                    pop.popdown()
                    if Path(value).is_absolute():self.folder.set_text(value)
                    self.send('folder '+str(n))
                b=button(None,label,select,'flat')
                b.get_child().set_ellipsize(Pango.EllipsizeMode.MIDDLE)
                b.get_child().set_max_width_chars(48)
                items.append(b)
            self.history.set_popover(pop)
        elif kind=='VNAME' and int(data[0])==self.selected:
            name=decode(data[1])
            if self.user_name:name=Path(self.name.get_text()).stem+Path(name).suffix
            self.set_name(name)


class XDM(Adw.Application):
    def __init__(self):
        super().__init__(application_id='io.local.XdmAdwaita')
    def do_activate(self):
        if hasattr(self,'win'):
            self.win.present()
            return
        self.get_style_manager().set_color_scheme(Adw.ColorScheme.DEFAULT)
        css=Gtk.CssProvider()
        def sync_scheme(manager, *_):
            css.props.prefers_color_scheme = Gtk.InterfaceColorScheme.DARK if manager.get_dark() else Gtk.InterfaceColorScheme.LIGHT
        sync_scheme(self.get_style_manager())
        self.get_style_manager().connect("notify::dark", sync_scheme)
        css.load_from_data(CSS + ''.join(f'.hue{i},.color{i} {{color:{c};}} .color{i} {{background:alpha({c},.18);}}' for i,c in enumerate(COLORS)).encode())
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),css,600)
        
        self.filters=[0,0]
        self.order=('date',True)
        self.nav=[]
        self.win=Adw.ApplicationWindow(application=self,title='Xtreme Download Manager',default_width=920,default_height=564)
        self.win.set_icon_name('xdm-cloud-randy')
        browser_settings=Gio.SimpleAction.new('browser-settings',None)
        browser_settings.connect('activate',self.open_browser_preferences)
        self.win.add_action(browser_settings)
        video_action=Gio.SimpleAction.new('video',None)
        video_action.connect('activate',lambda *_:self.show_video())
        self.win.add_action(video_action)
        Gtk.Window.set_default_icon_name('xdm-cloud-randy')
        self.overlay=Adw.ToastOverlay()
        self.win.set_content(self.overlay)
        root=box(True)
        self.overlay.set_child(root)
        header=Adw.HeaderBar()
        header.set_title_widget(Gtk.Label(label=self.win.get_title(),css_classes=['title']))
        header.pack_start(button('sidebar-show','Toggle sidebar',self.toggle,'only','flat'))
        root.append(header)
        body=box()
        body.set_vexpand(True)
        root.append(body)
        self.side=box(True,style='side')
        self.side.set_hexpand(False)
        self.side.set_size_request(190,-1)
        body.append(self.side)
        nav=box(True,style='nav')
        scroll=Gtk.ScrolledWindow(vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER,child=nav)
        self.side.append(scroll)
        self.navbox=nav
        self.categories=[]
        self.build_nav()
        main=box(True)
        main.set_hexpand(True)
        body.append(main)
        tools=box(gap=5,style='tools')
        main.append(tools)
        tools.append(self.new_menu())
        tools.append(button('user-trash','Clear',self.clear,'round'))
        tools.append(self.menu([(s,lambda i=i:self.sort(i)) for i,s in enumerate(['Newest first','Oldest first','Name A–Z','Name Z–A','Largest first','Smallest first'])],True))
        tools.append(button('preferences-system','Settings',self.settings,'flat'))
        self.search=Gtk.SearchEntry(placeholder_text='Search downloads…',halign=Gtk.Align.END,hexpand=True,valign=Gtk.Align.CENTER)
        self.search.connect('search-changed',lambda *_:self.render())
        tools.append(self.search)
        tools.append(self.options_menu())
        self.rows=box(True,12,'rows')
        self.view=Gtk.ScrolledWindow(css_classes=['download-view'],vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER)
        main.append(self.view)
        self.win.add_tick_callback(self.resize)
        self.width=-1
        self.start_engine()
        self.render()
        if '--minimized' not in sys.argv:self.win.present()
    def build_nav(self):
        nav=self.navbox
        while nav.get_first_child():nav.remove(nav.get_first_child())
        self.nav=[]
        for g,(heading,labels) in enumerate([('LIBRARY',['All Downloads','Incomplete','Completed']),('FILE TYPES',['All Types']+[n for k,n in self.categories])]):
            nav.append(Gtk.Label(label=heading,xalign=0,css_classes=['group']))
            for i,s in enumerate(labels):
                b=Gtk.Button(css_classes=['flat'])
                row=box(gap=8)
                b.set_child(row)
                if g:
                    row.append(Gtk.Label(label="●",width_request=16,css_classes=['dot',f'hue{i}']))
                else:
                    row.append(Gtk.Image(icon_name=['go-down-symbolic','document-open-recent-symbolic','object-select-symbolic'][i],pixel_size=15))
                row.append(Gtk.Label(label=s,xalign=0,hexpand=True,ellipsize=Pango.EllipsizeMode.END,tooltip_text=s))
                n=Gtk.Label(valign=Gtk.Align.CENTER,css_classes=['count'])
                row.append(n)
                self.nav.append((g,i,b,n))
                b.connect('clicked',lambda _,a=g,k=i:self.select(a,k))
                nav.append(b)
    def resize(self,w,*_):
        width=w.get_width()
        if width>0 and width!=self.width:
            if width<775 and self.width>=775 or self.width==-1 and width<775:
                self.side.set_visible(False)
            self.width=width
            self.search.set_size_request(240 if width>1040 else 185,-1)
        return True
    def toggle(self):
        self.side.set_visible(not self.side.get_visible())
    def options_menu(self):
        model=Gio.Menu()
        for section in [
            [('new','New download','<Control>n',self.new),
             ('find','Search downloads','<Control>f',self.search.grab_focus),
             ('clear','Clear completed',None,self.clear)],
            [('sidebar','Toggle sidebar','F9',self.toggle),
             ('settings','Settings','<Control>comma',self.settings)],
            [('classic','Open classic XDM',None,lambda:self.send('classic')),
             ('update','Check for update',None,lambda:self.send('contextMenu MENU_UPDATE')),
             ('help','Help and Support','F1',lambda:self.send('contextMenu MENU_HELP_SUP')),
             ('about','About XDM',None,lambda:self.send('contextMenu MENU_ABOUT'))],
            [('close','Hide window','<Control>w',self.win.close),
             ('exit','Exit XDM','<Control>q',lambda:self.send('contextMenu MENU_EXIT'))]]:
            group=Gio.Menu()
            for key,title,accel,callback in section:
                action=Gio.SimpleAction.new(key,None)
                action.connect('activate',lambda a,p,fn=callback:fn())
                self.win.add_action(action)
                if accel:
                    self.set_accels_for_action('win.'+key,[accel])
                group.append(title,'win.'+key)
            model.append_section(None,group)
        self.options=Gtk.MenuButton(child=Gtk.Label(label='☰',css_classes=['title-3']),menu_model=model,
                                    tooltip_text='Main menu (F10)',primary=True,
                                    css_classes=['flat'],valign=Gtk.Align.CENTER)
        return self.options
    def menu(self,options,sort=False):
        m=Gtk.MenuButton(css_classes=['flat'] if sort else [],valign=Gtk.Align.CENTER)
        if sort:
            m.set_child(Adw.ButtonContent(icon_name='view-sort-descending-symbolic',label='Sort'))
        else:
            m.set_icon_name('view-more-symbolic')
            m.set_tooltip_text('More actions')
        content=box(True)
        p=Gtk.Popover(child=content)
        m.set_popover(p)
        for title,fn in options:
            content.append(button(None,title,lambda f=fn:(p.popdown(),f()),'flat'))
        return m
    def start_engine(self):
        self.progress={}
        self.segments={}
        self.pending=set()
        self.errors={}
        self.widgets={}
        self.records={}
        self.ready=False
        self.win.set_hide_on_close(True)
        self.hold()
        root=Path(__file__).resolve().parent
        app=Path.home()/'.local/opt/xdm-app-9.0.13/lib'
        runtime=app/'runtime/bin/java'
        libs=app/'app'
        cmd=[str(runtime),'-Djpackage.app-version=9.0.13',f'-Djpackage.app-path={root}/xdm-app',
             f'-Dflatlaf.nativeLibraryPath={libs}',f'-Dxdm.torrent.library={libs}/libxdmtorrent.so',
             f'-Dxdm.app.dir={libs}','--enable-native-access=xdm.app','-XX:TieredStopAtLevel=1',
             '-XX:+UseCompactObjectHeaders','-Xms6m','-XX:MinHeapFreeRatio=1','-XX:MaxHeapFreeRatio=5',
             '--patch-module',f'xdm.app={root}/bridge','-m','xdm.app/local.Bridge',self.accent()]
        self.engine=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
        self.get_style_manager().connect('notify::accent-color',lambda *_:self.send('theme '+self.accent()))
        def read():
            for line in self.engine.stdout:
                GLib.idle_add(self.receive,line.rstrip('\n').split('\t'))
            GLib.idle_add(self.engine_closed,self.engine.wait())
        threading.Thread(target=read,daemon=True).start()
    def accent(self):
        c=self.get_style_manager().get_accent_color_rgba()
        return ''.join(f'{round(v*255):02x}' for v in (c.red,c.green,c.blue))
    def engine_closed(self,code):
        if self.ready and code==0:
            self.quit()
        else:
            self.win.present()
            d=Adw.AlertDialog(heading='XDM engine unavailable',body='Another XDM instance may already be running. Exit it from its menu and reopen XDM.' if not code else 'The XDM engine stopped. Check the logs in ~/.local/share/xdm-app/logs.')
            d.add_response('close','Close')
            d.connect('closed',lambda *_:self.quit())
            d.present(self.win)
    def send(self,line):
        try:
            self.engine.stdin.write(line+'\n')
            self.engine.stdin.flush()
        except (OSError,ValueError):
            self.toast('XDM engine unavailable')
    def receive(self,parts):
        kind,*data=parts
        if kind=='LIST':
            self.ready=True
            self.records={r.id:r for r in map(Record,data)}
            for key in list(self.segments):
                if key not in self.records or self.records[key].done:self.segments.pop(key)
            self.render()
            for key in list(self.pending):
                if key in self.records:
                    self.pending.discard(key)
                    self.show_progress(key)
            for key,ui in list(self.progress.items()):
                self.update_progress(key,ui)
        elif kind=='SEGMENTS':
            key,total,count,spans,*slots=data
            old=self.segments.get(key,EMPTY)
            ranges=tuple(tuple(map(int,p.split(':'))) for p in spans.split())
            states=tuple((s,int(n)) for s,n in (v.split(':') for v in slots))
            snapshot=(int(total),int(count),ranges,states or old[3]) if int(count) else (*old[:3],states)
            self.segments[key]=snapshot
            if key in self.records:self.records[key].sync_http(snapshot)
            if key in self.widgets and key in self.records:
                self.widgets[key][1].set_text(self.records[key].description())
                self.widgets[key][2].update(self.records[key],snapshot)
            if key in self.progress:self.update_progress(key,self.progress[key])
        elif kind=='VSTART':
            self.video=VideoWindow(self,decode(data[0]),decode(data[1]))
            self.video.present()
        elif kind.startswith('V') and self.video:self.video.receive(kind,data)
        elif kind=='ERROR' and self.video:
            self.video.lock(False)
            self.video.footnote.set_text(data[0])
        elif kind=='PREFS':
            self.pref_loading=False
            if not self.preferences:self.preferences=Preferences(self,data)
            self.preferences.present()
        elif kind=='PREFS_DONE':
            if self.preferences:
                self.preferences.committed=True
                self.preferences.close()
        elif kind=='ERROR' and self.preferences:
            self.preferences.message.set_text('Could not apply settings. '+data[0])
            self.preferences.save.set_sensitive(True)
        elif kind=='PRESENT':self.win.present()
        elif kind=='COMPLETE':self.complete(data)
        elif kind=='CONFIG':
            theme,key,asc,*categories=data
            new=[(item.split(' ')[0],decode(item.split(' ')[1])) for item in categories]
            if new!=self.categories:
                self.categories=new
                self.filters[1]=0
                self.build_nav()
            self.get_style_manager().set_color_scheme({'light':Adw.ColorScheme.FORCE_LIGHT,'dark':Adw.ColorScheme.FORCE_DARK}.get(theme.lower(),Adw.ColorScheme.DEFAULT))
            self.order=({'NAME':'lower','SIZE':'size'}.get(key,'date'),asc!='true')
            self.render()
        elif kind=='MENU':
            key,*options=data
            if key not in self.widgets:return
            m=self.widgets[key][4]
            content=box(True)
            pop=m.get_popover()
            pop.set_child(content)
            for pair in options:
                action,label=pair.split(' ',1)
                b=button(None,decode(label),lambda a=action:(pop.popdown(),self.send(f'row {key} {a}')),'flat')
                b.get_child().set_xalign(0)
                content.append(b)

        elif kind=='PROGRESS':
            self.errors.pop(data[0],None)
            self.pending.add(data[0])
            if data[0] in self.records:
                self.pending.discard(data[0])
                self.show_progress(data[0])
        elif kind=='FAIL':
            self.errors[data[0]]=decode(data[1])
            if data[0] in self.progress:self.update_progress(data[0],self.progress[data[0]])
        elif kind=='HTTP':self.http(data)
        elif kind=='ERROR':
            self.pref_loading=False
            self.toast(data[0])
    def select(self,g,i):
        self.filters[g]=i
        self.render()
    def render(self):
        items=list(self.records.values())
        def matches(r,g,i):
            return not i or (r.cat_id==self.categories[i-1][0] if g else int(r.done)+1==i)
        for g,i,b,n in self.nav:
            (b.add_css_class if self.filters[g]==i and (not g or i) else b.remove_css_class)('chosen')
            n.set_text(str(sum(matches(r,g,i) for r in items)))
        q=self.search.get_text().strip().casefold()
        visible=[r for r in items if q in r.name.casefold() and all(matches(r,g,i) for g,i in enumerate(self.filters))]
        key,desc=self.order
        visible.sort(key=lambda r:getattr(r,key),reverse=desc)
        ids=[r.id for r in visible]
        if ids!=list(self.widgets) or not visible:
            while self.rows.get_first_child():self.rows.remove(self.rows.get_first_child())
            self.widgets={}
            if not visible:
                self.view.set_child(Adw.StatusPage(title=('No matches' if items else 'No downloads') if self.ready else 'Starting XDM…',icon_name='folder-download-symbolic',description='Try another filter or search.' if items else 'Choose New to start a download.'))
                return
            self.view.set_child(self.rows)
            for r in visible:self.make_card(r)
        for r in visible:
            r.sync_http(self.segments.get(r.id,EMPTY))
            name,meta,bar,action,menu=self.widgets[r.id]
            name.set_text(r.name)
            meta.set_text(r.description())
            bar.set_visible(not r.done)
            bar.update(r,self.segments.get(r.id,EMPTY))
            action.set_icon_name(('folder-open' if r.done else 'media-playback-start' if r.stopped else 'media-playback-pause')+'-symbolic')
            action.set_tooltip_text('Open folder' if r.done else 'Resume' if r.stopped else 'Pause')
            action.set_sensitive(r.status not in ('MOVING','ASSEMBLING'))
    def make_card(self,r):
        key=r.id
        card=box(gap=10,style='card')
        card.add_css_class('entrycard')
        tile=Gtk.Image(icon_name=ICONS[r.category]+'-symbolic',pixel_size=17,valign=Gtk.Align.CENTER,css_classes=['tile',f'color{r.category}'])
        card.append(tile)
        labels=box(True,3)
        labels.set_hexpand(True)
        name=Gtk.Label(xalign=0,ellipsize=Pango.EllipsizeMode.MIDDLE,css_classes=['file'])
        meta=Gtk.Label(xalign=0,ellipsize=Pango.EllipsizeMode.END,css_classes=['meta'])
        bar=SegmentBar(6)
        for child in (name,meta,bar):labels.append(child)
        card.append(labels)
        actions=box(style='linked')
        actions.set_valign(Gtk.Align.CENTER)
        action=button('folder-open','Open folder',lambda:self.primary(key),'only')
        actions.append(action)
        actions.append(button('user-trash','Delete',lambda:self.send('row '+key+' TOOL_DELETE'),'only'))
        menu=Gtk.MenuButton(icon_name='view-more-symbolic',tooltip_text='More actions')
        menu.set_popover(Gtk.Popover(child=Gtk.Label(label='…')))
        menu.connect('notify::active',lambda m,*_:self.send('menu '+key) if m.get_active() and m.get_popover() else None)
        actions.append(menu)
        card.append(actions)
        self.widgets[key]=(name,meta,bar,action,menu)
        self.rows.append(card)
        click=Gtk.GestureClick(button=1)
        click.connect('released',lambda *_:self.send('row '+key+' CTX_OPEN_FILE') if self.records[key].done else self.show_progress(key))
        labels.add_controller(click)
        right=Gtk.GestureClick(button=3)
        right.connect('pressed',lambda *_:menu.popup())
        card.add_controller(right)
    def primary(self,key):
        r=self.records[key]
        self.send('row '+key+' '+('CTX_OPEN_FOLDER' if r.done else 'MENU_RESUME' if r.stopped else 'MENU_PAUSE'))
    def toast(self,s):
        self.overlay.add_toast(Adw.Toast(title=s))
    def clear(self):self.send('clear')
    video=None
    def show_video(self):
        if self.video:self.video.present()
        else:self.send('video open')
    preferences=None
    def open_browser_preferences(self,*_):
        self.pref_page=3
        if self.preferences:self.preferences.nav.select_row(self.preferences.nav.get_row_at_index(3))
        self.settings()
    def settings(self):
        if self.preferences:self.preferences.present()
        elif not getattr(self,'pref_loading',False):
            self.pref_loading=True
            self.send('preferences')
    def new(self):self.new_button.popup()
    def new_menu(self):
        m=self.new_button=Gtk.MenuButton(valign=Gtk.Align.CENTER,css_classes=['round','suggested-action'])
        m.set_child(Adw.ButtonContent(icon_name='list-add-symbolic',label='New'))
        content=box(True,2)
        pop=Gtk.Popover(child=content)
        m.set_popover(pop)
        for icon,title,cmd in [
            ('folder-download','HTTP/Web download','http'),
            ('video-x-generic','Video download','newMenu NEW_VIDEO_DOWNLOAD'),
            ('network-transmit-receive','Torrent download','newMenu NEW_TORRENT_DOWNLOAD'),
            ('media-playback-start','HLS/DASH download','newMenu MENU_STREAM_DOWNLOAD'),
            ('view-list','Batch download','newMenu MENU_BATCH_DOWNLOAD')]:
            b=button(None,title,lambda c=cmd:(pop.popdown(),self.show_video() if c=='newMenu NEW_VIDEO_DOWNLOAD' else self.send(c)),'flat')
            line=box(gap=12)
            line.append(Gtk.Image(icon_name=icon+'-symbolic'))
            line.append(Gtk.Label(label=title,xalign=0))
            b.set_child(line)
            content.append(b)
        return m
    def sort(self,index):
        key,desc=[('date',True),('date',False),('lower',False),('lower',True),('size',True),('size',False)][index]
        self.order=(key,desc)
        self.send('sortMenu SORT_'+('NAME' if key=='lower' else key.upper())+('_DESC' if desc else '_ASC'))
        self.render()
    def http(self,data):
        seg,lo,hi,*choices=data
        pairs=[tuple(map(decode,s.split(' '))) for s in choices]
        d=Adw.Dialog(title='HTTP/Web download',content_width=565)
        view=Adw.ToolbarView()
        d.set_child(view)
        view.add_top_bar(Adw.HeaderBar())
        form=box(True,12,'rows')
        view.set_content(form)
        group=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list'])
        form.append(group)
        url=Adw.EntryRow(title='Download URL')
        name=Adw.EntryRow(title='File name · optional')
        cat=Adw.ComboRow(title='Category',model=Gtk.StringList.new([n for n,_ in pairs]),selected=len(pairs)-1)
        folder=Adw.EntryRow(title='Save to',text=pairs[-1][1])
        cat.connect('notify::selected',lambda *_:folder.set_text(pairs[cat.get_selected()][1]))
        def choose():
            picker=Gtk.FileDialog(title='Choose download folder')
            def result(obj,res):
                try:
                    path=obj.select_folder_finish(res).get_path()
                    if path:folder.set_text(path)
                except GLib.Error:pass
            picker.select_folder(self.win,None,result)
        folder.add_suffix(button('folder-open','Choose folder',choose,'only','flat'))
        count=Adw.SpinRow.new_with_range(int(lo),int(hi),1)
        count.set_title('Connections per download')
        count.set_value(int(seg))
        for row in (url,name,cat,folder,count):group.append(row)
        error=Gtk.Label(xalign=0,wrap=True,css_classes=['error'],visible=False)
        form.append(error)
        def submit(mode):
            link=url.get_text().strip()
            file=name.get_text().strip()
            path=folder.get_text().strip()
            try:valid=urlsplit(link).scheme in ('http','https') and bool(urlsplit(link).hostname)
            except ValueError:valid=False
            if mode!='advanced' and not valid:msg='Enter an HTTP or HTTPS address.'
            elif '/' in file or file in ('.','..'):msg='Enter a file name without a directory.'
            elif not Path(path).is_absolute():msg='Choose an absolute folder path.'
            else:
                self.send(f'http {mode} {encode(link)} {encode(file)} {cat.get_selected()} {encode(path)} {int(count.get_value())}')
                d.close()
                return
            error.set_text(msg)
            error.set_visible(True)
        actions=box(gap=8)
        actions.append(button(None,'More options…',lambda:submit('advanced'),'flat'))
        actions.append(Gtk.Box(hexpand=True))
        actions.append(button(None,'Cancel',d.close,'flat'))
        actions.append(button(None,'Download later',lambda:submit('later')))
        actions.append(button(None,'Download',lambda:submit('now'),'suggested-action'))
        form.append(actions)
        url.connect('entry-activated',lambda *_:submit('now'))
        d.present(self.win)
        url.grab_focus()
        def paste(obj,res):
            try:
                link=(obj.read_text_finish(res) or '').strip()
                if not url.get_text() and link.startswith(('https://','http://')) and not any(c.isspace() for c in link):url.set_text(link)
            except GLib.Error:pass
        self.win.get_clipboard().read_text_async(None,paste)
    def show_progress(self,key):
        r=self.records[key]
        if r.done:return
        if r.kind=='Torrent':self.send('details '+key);return
        if key in self.progress:
            self.progress[key][0].present()
            return
        w=Adw.ApplicationWindow(application=self,title='Download progress',default_width=465,resizable=False)
        root=box(True)
        w.set_content(root)
        root.append(Adw.HeaderBar())
        body=box(True,15,'rows')
        root.append(body)
        card=box(True,13,'card')
        card.add_css_class('entrycard')
        top=box(gap=10)
        top.append(Gtk.Image(icon_name='folder-download-symbolic',pixel_size=22,css_classes=['accent']))
        name=Gtk.Label(hexpand=True,xalign=0,ellipsize=Pango.EllipsizeMode.MIDDLE,css_classes=['heading'],max_width_chars=38)
        percent=Gtk.Label(css_classes=['heading','accent'])
        top.append(name);top.append(percent)
        card.append(top)
        bar=SegmentBar(12)
        card.append(bar)
        info=Gtk.Label(xalign=0,wrap=True,max_width_chars=48)
        card.append(info)
        body.append(card)
        connections=Connections()
        body.append(connections)
        actions=box(gap=8)
        def details():
            self.send('details '+key)
            w.close()
        def cancel():
            if self.records[key].status in ('DOWNLOADING','READY'):self.primary(key)
            w.close()
        more=button(None,'Details & limits',details,'flat')
        actions.append(more)
        actions.append(Gtk.Box(hexpand=True))
        actions.append(button(None,'Cancel',cancel))
        toggle=button(None,'Pause',lambda:self.primary(key),'suggested-action')
        actions.append(toggle)
        body.append(actions)
        w.connect('close-request',lambda *_:self.progress.pop(key,None) is None and False)
        self.progress[key]=(w,name,percent,bar,info,toggle,more,connections)
        self.update_progress(key,self.progress[key])
        w.present()
    def update_progress(self,key,ui):
        w,name,percent,bar,info,toggle,more,connections=ui
        r=self.records.get(key)
        if not r or r.done:
            w.close()
            return
        name.set_text(r.name)
        percent.set_text(f'{int(r.fraction*100)}%')
        snapshot=self.segments.get(key,EMPTY)
        bar.update(r,snapshot)
        connections.update(r,snapshot)
        info.set_text(r.description()+('\n'+self.errors[key][:180] if r.status=='ERROR' and key in self.errors else ''))
        toggle.set_label('Resume' if r.stopped else 'Pause')
        toggle.set_sensitive(r.status not in ('MOVING','ASSEMBLING'))
        more.set_sensitive(r.status=='DOWNLOADING')

    def complete(self,data):
        key,path,file,total,note=data
        w=Adw.ApplicationWindow(application=self,title='Download complete',default_width=475,resizable=False)
        root=box(True)
        w.set_content(root)
        root.append(Adw.HeaderBar())
        body=box(True,14,'rows')
        root.append(body)
        row=box(gap=12,style='card')
        row.add_css_class('entrycard')
        row.append(Gtk.Image(icon_name='object-select-symbolic',css_classes=['accent'],pixel_size=26))
        labels=box(True,5)
        labels.set_hexpand(True)
        for value,css in [(decode(file),'heading'),(decode(path),'dim-label'),(size(int(total)),'dim-label')]:
            labels.append(Gtk.Label(label=value,xalign=0,selectable=True,max_width_chars=40,ellipsize=Pango.EllipsizeMode.MIDDLE,tooltip_text=value,css_classes=[css]))
        row.append(labels)
        body.append(row)
        if note:body.append(Gtk.Label(label=decode(note),wrap=True,max_width_chars=45))
        actions=box(gap=8)
        actions.append(button(None,'More options…',lambda:(self.send('done '+key),w.close()),'flat'))
        actions.append(Gtk.Box(hexpand=True))
        for label,act in [('Open folder','CTX_OPEN_FOLDER'),('Open file','CTX_OPEN_FILE')]:
            actions.append(button(None,label,lambda a=act:(self.send('row '+key+' '+a),w.close()),'suggested-action' if act=='CTX_OPEN_FILE' else 'raised'))
        body.append(actions)
        def dismiss(*_):
            self.send('dismiss '+key)
            return False
        w.connect('close-request',dismiss)
        w.present()

if __name__=='__main__':
    GLib.set_prgname('xdm-app')
    GLib.set_application_name('XDM')
    XDM().run([])
