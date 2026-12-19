package local;
import xdm.app.*;
import java.io.*;
import java.awt.*;
import java.awt.event.*;
import javax.swing.*;
import java.util.Base64;
import java.nio.charset.StandardCharsets;
import xdm.app.ui.components.*;
import xdm.app.ui.screens.*;
import xdm.manager.DbRecord;

public class Bridge {
    static final PrintStream channel=System.out;
    static AppContext ctx;
    static JFrame frame;
    static Object bar;
    static String last="", config="";
    static String encode(String value){
        return Base64.getEncoder().encodeToString(value.getBytes(StandardCharsets.UTF_8));
    }
    static Object field(Object o,String key)throws Exception {
        var f=o.getClass().getDeclaredField(key);
        f.setAccessible(true);
        return f.get(o);
    }
    static void theme(String hex){
        Color accent=Color.decode("#"+hex);
        boolean dark=UIManager.getColor("Panel.background").getRed()<128;
        for(String key:new String[]{"Component.accentColor","Component.focusColor","ProgressBar.foreground","Button.default.background","Button.default.borderColor","CheckBox.icon.selectedBackground","CheckBox.icon.selectedBorderColor","XDM.accent","Slider.trackValueColor"})
            UIManager.put(key,accent);
        for(String key:new String[]{"Button.arc","Component.arc","TextComponent.arc","ProgressBar.arc","ScrollBar.thumbArc","PopupMenu.borderCornerRadius"}) UIManager.put(key,14);
        UIManager.put("Button.default.foreground",Color.WHITE);
        UIManager.put("Button.default.boldText",true);
        UIManager.put("Button.minimumHeight",31);
        UIManager.put("Component.minimumHeight",30);
        UIManager.put("Button.margin",new Insets(4,12,4,12));
        if(dark){
            for(String key:new String[]{"Panel.background","RootPane.background","ToolBar.background","XDM.sidebar.background"}) UIManager.put(key,new Color(0x292929));
            for(String key:new String[]{"Table.background","List.background","XDM.list.background"}) UIManager.put(key,new Color(0x1d1d1d));
            for(String key:new String[]{"TextField.background","TextArea.background","ComboBox.background","Spinner.background","PasswordField.background"}) UIManager.put(key,new Color(0x353535));
            UIManager.put("Button.background",new Color(0x424242));
            UIManager.put("Button.borderColor",new Color(0x464646));
            UIManager.put("Component.borderColor",new Color(0x505050));
            UIManager.put("XDM.sidebar.selectionBackground",new Color((82+accent.getRed())/3,(82+accent.getGreen())/3,(82+accent.getBlue())/3));
        }
        for(Window w:Window.getWindows()) if(w.isShowing())w.repaint();
    }
    static void style(Window w){
        if(w instanceof ProgressWindow p){
            p.getLblFileName().setFont(p.getLblFileName().getFont().deriveFont(Font.BOLD,15f));
            p.getLblStat().setForeground(UIManager.getColor("Component.accentColor").brighter());
            p.setSize(Math.max(490,p.getWidth()),p.getHeight());
        }
        if(w instanceof RootPaneContainer root){
            JButton b=root.getRootPane().getDefaultButton();
            if(b!=null) b.putClientProperty("JButton.buttonType","roundRect");
        }
    }
    static void snapshot(){
        var cfg=ctx.getConfig();
        String prefs="CONFIG\t"+cfg.getTheme()+"\t"+cfg.getSortKey()+"\t"+cfg.getSortAscending();
        for(var cat:cfg.getCategories())prefs+="\t"+cat.getId()+" "+encode(new DestinationPicker.Item(cat).toString());
        if(!prefs.equals(config)){config=prefs;channel.println(config);}
        StringBuilder out=new StringBuilder("LIST");
        var db=ctx.getDb();
        synchronized(db){
            for(int i=0;i<db.getSize();i++){
                var r=db.getOrNull(i);
                if(r==null)continue;
                out.append("\t").append(r.getId()).append(" ").append(r.getStatus()).append(" ").append(r.getProgress()).append(" ").append(r.getDownloaded()).append(" ").append(r.getSize()).append(" ").append((long)r.getSpeed()).append(" ").append(r.getEta()).append(" ").append(r.getDate()).append(" ").append(r.getCategoryId()).append(" ").append(r.getDownloadType()).append(" ").append(encode(r.getFileName()));
            }
        }
        String current=out.toString();
        if(!last.equals(current)){channel.println(current);last=current;}
    }
    static IAppInstance original;
    static volatile boolean connected=true;
    static final java.util.Map<Long,Object[]> completions=new java.util.concurrent.ConcurrentHashMap<>();
    // Forward the original tracker snapshots. A slot may be reused by several chunks.
    static void segments(Object[] args){
        var parts=(java.util.Collection<?>)args[7];
        var slots=(java.util.List<?>)args[8];
        if(parts.isEmpty() && slots.isEmpty())return;
        long total=0, left=-1, right=-1;
        StringBuilder spans=new StringBuilder();
        for(Object item:parts){
            var part=(xdm.core.downloaders.web.SegmentProgress)item;
            long length=part.getLength(), start=part.getStart();
            if(length<=0)continue;
            total+=length;
            long count=Math.min(length,part.getDownloaded());
            if(count<=0)continue;
            // Merge adjacent filled intervals for playlists with thousands of chunks.
            if(right==start){right=start+count;continue;}
            if(left>=0)spans.append(left).append(':').append(right).append(' ');
            left=start;right=start+count;
        }
        if(left>=0)spans.append(left).append(':').append(right);
        var msg=new StringBuilder("SEGMENTS\t").append(args[0]).append('\t').append(total)
            .append('\t').append(parts.size()).append('\t').append(spans);
        for(Object item:slots){
            var slot=(xdm.core.downloaders.web.SlotProgress)item;
            msg.append('\t').append(slot.getStatus()).append(':').append(slot.getBytes());
        }
        channel.println(msg);
    }
    static void bindProgress(){
        original=ctx.getApp();
        ctx.setApp((IAppInstance)java.lang.reflect.Proxy.newProxyInstance(IAppInstance.class.getClassLoader(),new Class[]{IAppInstance.class},(o,m,a)->{
            if(connected && m.getName().equals("updateProgressWindow"))segments(a);
            if(connected && m.getName().equals("showAppWindow")){
                channel.println("PRESENT");return null;
            }
            if(connected && m.getName().equals("showDownloadCompleteWindow")){
                completions.put((Long)a[0],a);
                channel.println("COMPLETE\t"+a[0]+"\t"+encode((String)a[1])+"\t"+encode((String)a[2])+"\t"+a[3]+"\t"+encode(a[4]==null?"":a[4].toString()));
                return null;
            }
            if(connected && m.getName().equals("showProgressWindow")){
                var record=ctx.getDb().getById((Long)a[0]);
                if(record!=null && !"Torrent".equals(record.getDownloadType().toString())){
                    channel.println("PROGRESS\t"+a[0]);
                    return null;
                }
            }
            if(connected && m.getName().equals("showProgressError"))
                channel.println("FAIL\t"+a[0]+"\t"+encode(String.valueOf(a[1])));
            try{return m.invoke(original,a);}catch(java.lang.reflect.InvocationTargetException e){throw e.getCause();}
        }));
    }
    static String decode(String s){return new String(Base64.getDecoder().decode(s),StandardCharsets.UTF_8);}
    static void http(String[] a)throws Exception{
        NewDownloadWindow w=new NewDownloadWindow();
        try{
            JTextField url=(JTextField)field(w,"txtUrl"), name=(JTextField)field(w,"txtFileName");
            var picker=(DestinationPicker)field(w,"picker");
            var seg=(JSpinner)field(w,"spnSegments");
            seg.setValue(ctx.getConfig().getMaxSegments());
            if(a.length==1){
                picker.reset("","",null);
                var categories=picker.getCategoryCombo();
                var model=(SpinnerNumberModel)seg.getModel();
                var msg=new StringBuilder("HTTP\t"+seg.getValue()+"\t"+model.getMinimum()+"\t"+model.getMaximum());
                for(int i=0;i<categories.getItemCount();i++){
                    categories.setSelectedIndex(i);
                    msg.append("\t").append(encode(categories.getItemAt(i).toString())).append(" ").append(encode(picker.getTargetFolder()));
                }
                channel.println(msg);
                return;
            }
            url.setText(decode(a[2]));
            String file=decode(a[3]);
            if(!file.isBlank())name.setText(file);
            picker.reset(name.getText(),url.getText(),null);
            picker.getCategoryCombo().setSelectedIndex(Integer.parseInt(a[4]));
            String folder=decode(a[5]);
            if(!folder.equals(picker.getTargetFolder())){
                var change=DestinationPicker.class.getDeclaredMethod("folderChosen",String.class);
                change.setAccessible(true); change.invoke(picker,folder);
            }
            seg.setValue(Integer.parseInt(a[6]));
            if(a[1].equals("advanced")){
                ((JLabel)field(w,"lblIgnore")).setVisible(false);
                var fit=w.getClass().getDeclaredMethod("adjustSize"); fit.setAccessible(true); fit.invoke(w);
                w.setLocationRelativeTo(null);w.setVisible(true);return;
            }
            w.pack();
            ((JButton)field(w,a[1].equals("later")?"btnLater":"btnDownload")).doClick(0);
            if(w.isDisplayable()){w.setLocationRelativeTo(null);w.setVisible(true);}
        }finally{if(!w.isVisible())w.dispose();}
    }
    // Use XDM's own settings form as the edit buffer and commit through its Save button.
    static SettingsWindow prefs;
    static BrowserExtensionPanel browsers;
    static final java.util.Map<String,Object> controls=new java.util.LinkedHashMap<>();
    static void register(String panel,String names)throws Exception{
        Object container=field(prefs,panel);
        for(String key:names.split(" "))controls.put(key,field(container,key));
    }
    static Component tile(int i){
        return ((Container)browsers.getComponent(0)).getComponent(i);
    }
    static String icon(int i)throws Exception{
        JLabel label=(JLabel)((Container)tile(i)).getComponent(0);
        Icon icon=label.getIcon();
        var bitmap=new java.awt.image.BufferedImage(icon.getIconWidth()*2,icon.getIconHeight()*2,java.awt.image.BufferedImage.TYPE_INT_ARGB);
        Graphics2D pen=bitmap.createGraphics();
        pen.scale(2,2);
        pen.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);
        icon.paintIcon(label,pen,0,0);
        pen.dispose();
        var bytes=new ByteArrayOutputStream();
        javax.imageio.ImageIO.write(bitmap,"png",bytes);
        return Base64.getEncoder().encodeToString(bytes.toByteArray());
    }
    static void loadPrefs()throws Exception{
        closePrefs();
        prefs=new SettingsWindow();
        prefs.loadConfig();
        register("generalPanel","tglShowDwnPrg tglStartAutoDwn tglOverwrite optOnComplete tglPlaySound optTheme cmbUiScale optListMode cmbLang");
        register("downloadsPanel","tglSpeedLimiter spnSpeedLimiter spnMaxConn spnSplit cmbRetry");
        register("foldersPanel","txtDwnDir txtTmpDir tglAutoCategorize");
        register("browserMonitorPanel","txtFileExt txtVidExt cmbMinVidSize tglDetectSubtitles txtBlockedHosts tglGetServerTime");
        register("networkConfigPanel","optProxy txtProxyHost spProxyPort txtProxyUser txtProxyPass spReadTimeout tglIgnoreCertErrors");
        register("torrentPanel","tglKeepSession tglFixedPort spnPort tglPortMapping tglDht tglLsd tglPex cmbEncryption cmbClient tglAddTrackers txtTrackers tglDownLimit spnDownLimit tglUpLimit spnUpLimit tglSeed spnRatio spnMinutes");
        register("advancedConfigPanel","tglRunOnStartup tglNoSleep tglHalt tglWayland tglSwingChooser tglForceIpv4 tglSkipDupManifests tglFfmpeg txtFfmpeg tglMarkDownloads tglVirusScan txtVirusScan txtArgs");
        StringBuilder msg=new StringBuilder("PREFS");
        for(var entry:controls.entrySet()){
            var c=entry.getValue();
            msg.append('\t').append(entry.getKey()).append(' ');
            if(c instanceof JToggleButton t)msg.append("switch ").append(t.isSelected()).append(" ").append(t.isEnabled());
            else if(c instanceof JPasswordField)msg.append("password -");
            else if(c instanceof javax.swing.text.JTextComponent t)msg.append(c instanceof JTextArea?"area ":"text ").append(encode(t.getText()));
            else if(c instanceof JSpinner spinner){
                var m=(SpinnerNumberModel)spinner.getModel();
                msg.append("spin ").append(m.getValue()).append(" ").append(m.getMinimum()).append(" ").append(m.getMaximum()).append(" ").append(m.getStepSize());
            }else if(c instanceof JComboBox<?> combo){
                msg.append("choice ").append(combo.getSelectedIndex());
                for(int i=0;i<combo.getItemCount();i++)msg.append(" ").append(encode(combo.getItemAt(i).toString()));
            }else{
                var group=(Container)c;
                int index=0;
                for(int i=0;i<group.getComponentCount();i++)if(((AbstractButton)group.getComponent(i)).isSelected())index=i;
                msg.append("choice ").append(index);
                for(var b:group.getComponents())msg.append(" ").append(encode(((AbstractButton)b).getText()));
            }
        }
        var cfg=ctx.getConfig();
        msg.append("\tdefaults ").append(encode(String.join(", ",cfg.getDefFileExtensions()))).append(" ").append(encode(String.join(", ",cfg.getDefVideoExtensions()))).append(" ").append(encode(String.join(", ",cfg.getDefBlockedHosts())));
        if(browsers==null)browsers=new BrowserExtensionPanel();
        msg.append("\ticons");
        for(int i=0;i<5;i++)msg.append(" ").append(icon(i));
        var combo=(JComboBox<?>)field(browsers,"picker");
        var link=(JTextField)field(field(browsers,"link"),"urlField");
        msg.append("\tother");
        for(int i=0;i<combo.getItemCount();i++){
            combo.setSelectedIndex(i);
            msg.append(" ").append(encode(combo.getSelectedItem().toString())).append(":").append(encode(link.getText()));
        }
        channel.println(msg);
    }
    static void closePrefs(){
        if(prefs!=null)prefs.dispose();
        prefs=null;
        controls.clear();
    }
    static void applyPrefs(String[] a)throws Exception{
        if(prefs==null)throw new IllegalStateException("Settings closed");
        for(int i=2;i<a.length;i++){
            String[] pair=a[i].split(":",2);
            Object c=controls.get(pair[0]);
            String v=decode(pair[1]);
            if(c instanceof JToggleButton t)t.setSelected(Boolean.parseBoolean(v));
            else if(c instanceof javax.swing.text.JTextComponent t)t.setText(v);
            else if(c instanceof JSpinner spinner){
                if(spinner.getValue() instanceof Double)spinner.setValue(Double.valueOf(v));
                else spinner.setValue(Integer.valueOf(v));
            }else if(c instanceof JComboBox<?> combo)combo.setSelectedIndex(Integer.parseInt(v));
            else ((AbstractButton)((Container)c).getComponent(Integer.parseInt(v))).doClick(0);
        }
        if(a[1].equals("save")){
            ((JButton)field(prefs,"btnSave")).doClick(0);
        }else{
            ((JList<?>)field(prefs,"navList")).setSelectedIndex(Integer.parseInt(a[1]));
            prefs.setLocationRelativeTo(null);
            prefs.setVisible(true);
        }
        prefs=null;
        controls.clear();
        channel.println("PREFS_DONE");
    }
    // Keep XDM's video model, tool checks, format choices and task builder on the EDT.
    static VideoDownloadDialog video;
    static Timer videoTimer;
    static String videoState="",destState="";
    static Object shownInfo;
    static boolean sendingVideo=false,subBusy=false;
    static JButton vb(String k)throws Exception{return (JButton)field(video,k);}
    static JTextField vt(String k)throws Exception{return (JTextField)field(video,k);}
    static String label(Object o,String k)throws Exception{return encode(((JLabel)field(o,k)).getText().trim());}
    static DestinationPicker vp()throws Exception{return (DestinationPicker)field(video,"picker");}
    static String choices(JComboBox<?> c){
        var options=new java.util.StringJoiner(",");
        for(int i=0;i<c.getItemCount();i++)options.add(encode(c.getItemAt(i).toString()));
        return options.toString();
    }
    static void dest()throws Exception{
        var p=vp();
        var combo=p.getCategoryCombo();
        var folders=p.getFolderCombo();
        var m=(SpinnerNumberModel)((JSpinner)field(video,"spnSegments")).getModel();
        var state="VDEST\t"+combo.getSelectedIndex()+"\t"+choices(combo)+"\t"+encode(p.getTargetFolder())+"\t"+choices(folders)+"\t"+m.getValue()+"\t"+m.getMinimum()+"\t"+m.getMaximum();
        if(!state.equals(destState)){channel.println(state);destState=state;}
    }
    static void vfolder(String path)throws Exception{
        if(path.equals(vp().getTargetFolder()))return;
        var change=DestinationPicker.class.getDeclaredMethod("folderChosen",String.class);
        change.setAccessible(true);change.invoke(vp(),path);
    }
    static void vsubtitles()throws Exception{
        var panel=field(video,"subtitlesPanel");
        if(panel==null)return;
        var table=(JTable)field(panel,"table");
        var srt=(JCheckBox)field(panel,"chkSrt");
        var all=(JCheckBox)field(panel,"chkAllAuto");
        if(!all.isSelected())all.doClick(0);
        var msg=new StringBuilder("VSUB\t"+srt.isSelected()+"\t"+label(panel,"lblStatus"));
        for(int i=0;i<table.getRowCount();i++){
            Object row=table.getValueAt(i,0);
            if(!row.getClass().getSimpleName().equals("Sub"))continue;
            var sub=(xdm.app.ytdlp.YtSubtitle)field(row,"sub");
            var state=panel.getClass().getDeclaredMethod("state",row.getClass().getSuperclass().getDeclaredField("group").getType(),sub.getClass());
            state.setAccessible(true);
            var group=row.getClass().getSuperclass().getDeclaredField("group");
            group.setAccessible(true);
            msg.append("\t").append(i).append(" ").append(encode(sub.getKey())).append(" ").append(encode(SubtitlesPanel.Companion.languageName(sub))).append(" ").append(sub.getAuto()?(sub.getOriginal()?"auto":"translated"):"uploaded").append(" ").append(state.invoke(panel,group.get(row),sub));
        }
        channel.println(msg);
    }
    static void vpoll(){
        if(video==null)return;
        try{
            if(!video.isDisplayable()){vend(false);return;}
            String page=(String)field(video,"page");
            if(page.equals("playlist")){
                video.setVisible(true);video.toFront();vend(false);return;
            }
            Object notice=field(video,"notice");
            boolean visible=((JPanel)field(notice,"panel")).isVisible();
            var state=new StringBuilder("VSTATE\t"+page+"\t"+vb("btnNext").isEnabled()+"\t"+label(video,"lblVersions")+"\t"+vb("btnCheck").isEnabled()+"\t"+(visible?label(notice,"message"):"")+"\t"+(visible && ((JButton)field(notice,"update")).isVisible())+"\t"+vb("btnUpdateRetry").isVisible());
            if(page.equals("tools")){
                state.append("\t").append(label(video,"lblInstall")).append("\t").append(vb("btnInstallMissing").isEnabled()).append("\t").append(vb("btnInstallAll").isEnabled());
                for(var tool:((java.util.Map<?,?>)field(video,"toolRows")).values()){
                    state.append("\t").append(encode(((JTextField)field(tool,"path")).getText())).append("\t").append(label(tool,"status"));
                }
            }else if(page.equals("formats")){
                var info=(xdm.app.ytdlp.YtInfo)field(video,"info");
                if(info==null){
                    state.append("\t").append(((JProgressBar)field(video,"progress")).isVisible()?"loading":"error").append("\t").append(label(video,"lblLoading"));
                }else{
                    state.append("\t").append(sendingVideo?"sending":"ready");
                    if(shownInfo!=info){
                        var list=(JList<?>)field(video,"lstChoices");
                        var msg=new StringBuilder("VFORMATS\t"+encode(info.getTitle())+"\t"+encode(vt("txtFileName").getText())+"\t"+info.getSubtitles().size());
                        for(int i=0;i<list.getModel().getSize();i++){
                            var choice=(xdm.app.ytdlp.VideoChoice)list.getModel().getElementAt(i);
                            msg.append("\t").append(encode(choice.getLabel())).append(" ").append(choice.getAudioOnly()).append(" ").append(choice.getSize()).append(" ").append(choice.getSizeExact());
                        }
                        channel.println(msg);shownInfo=info;
                        destState="";vsubtitles();
                    }
                    dest();
                    if(subBusy && field(field(video,"subtitlesPanel"),"active")==null){subBusy=false;vsubtitles();}
                }
            }
            if(!state.toString().equals(videoState)){videoState=state.toString();channel.println(videoState);}
        }catch(Exception ex){ex.printStackTrace();video.setVisible(true);vend(false);}
    }
    static void vend(boolean dispose){
        if(videoTimer!=null)videoTimer.stop();
        if(dispose && video!=null)video.dispose();
        video=null;shownInfo=null;videoState="";destState="";sendingVideo=false;subBusy=false;
        channel.println("VCLOSE");
    }
    static void videoCommand(String[] a)throws Exception{
        if(a[1].equals("open")){
            if(video!=null)return;
            video=new VideoDownloadDialog(null);
            video.addNotify();
            channel.println("VSTART\t"+encode(vt("txtUrl").getText())+"\t"+encode(vt("txtExtraArgs").getText()));
            videoTimer=new Timer(320,e->vpoll());
            videoTimer.start();vpoll();return;
        }
        if(video==null)return;
        switch(a[1]){
            case "close" -> {if(a.length>2)vt("txtExtraArgs").setText(decode(a[2]));vend(true);return;}
            case "tools","next","check","retry","missing","all","back" -> {
                String btn=switch(a[1]){
                    case "tools" -> "btnToolsPage";case "next" -> "btnNext";
                    case "check" -> "btnCheck";case "retry" -> "btnUpdateRetry";
                    case "missing" -> "btnInstallMissing";case "all" -> "btnInstallAll";
                    default -> "btnBack";};
                vb(btn).doClick(0);
            }
            case "update","dismiss" -> ((JButton)field(field(video,"notice"),a[1].equals("update")?"update":"close")).doClick(0);
            case "path" -> {
                var t=((java.util.Map<?,?>)field(video,"toolRows")).values().toArray()[Integer.parseInt(a[2])];
                var f=(JTextField)field(t,"path");f.setText(decode(a[3]));f.postActionEvent();
            }
            case "get" -> {
                vt("txtUrl").setText(decode(a[2]));
                vt("txtExtraArgs").setText(decode(a[3]));
                vb("btnGet").doClick(0);
            }
            case "category" -> vp().getCategoryCombo().setSelectedIndex(Integer.parseInt(a[2]));
            case "add" -> vp().getAddButton().doClick(0);
            case "folder" -> vp().getFolderCombo().setSelectedIndex(Integer.parseInt(a[2]));
            case "name" -> {
                var list=(JList<?>)field(video,"lstChoices");
                list.setSelectedIndex(Integer.parseInt(a[2]));
                channel.println("VNAME\t"+a[2]+"\t"+encode(vt("txtFileName").getText()));
            }
            case "srt" -> {
                var check=(JCheckBox)field(field(video,"subtitlesPanel"),"chkSrt");
                if(check.isSelected()!=Boolean.parseBoolean(a[2]))check.doClick(0);
            }
            case "download","sub" -> {
                ((JList<?>)field(video,"lstChoices")).setSelectedIndex(Integer.parseInt(a[2]));
                vt("txtFileName").setText(decode(a[3]));
                vfolder(decode(a[4]));
                ((JSpinner)field(video,"spnSegments")).setValue(Integer.parseInt(a[5]));
                if(a[1].equals("download")){
                    if(!vb("btnDownload").isEnabled())throw new IllegalStateException("Select a format and file name");
                    vb("btnDownload").doClick(0);sendingVideo=!vb("btnDownload").isEnabled();
                }else{
                    var panel=field(video,"subtitlesPanel");
                    var table=(JTable)field(panel,"table");
                    int i=Integer.parseInt(a[6]);
                    if(!table.editCellAt(i,1))throw new IllegalStateException("Subtitle unavailable");
                    ((JButton)field(table.getCellEditor(),"button")).doClick(0);
                    SwingUtilities.invokeLater(()->{if(video!=null)subBusy=true;});
                }
            }
        }
        vpoll();
    }
    static void request(String line){
        try{
            String[] a=line.split(" ",-1);
            switch(a[0]){
                case "preferences" -> loadPrefs();
                case "discard" -> closePrefs();
                case "apply" -> applyPrefs(a);
                case "browser" -> {
                    var t=tile(Integer.parseInt(a[1]));
                    t.dispatchEvent(new MouseEvent(t,MouseEvent.MOUSE_CLICKED,System.currentTimeMillis(),0,1,1,1,false,MouseEvent.BUTTON1));
                }
                case "video" -> videoCommand(a);
                case "http" -> http(a);
                case "done","dismiss" -> {
                    var info=completions.remove(Long.parseLong(a[1]));
                    if(info!=null && a[0].equals("done")) original.showDownloadCompleteWindow((Long)info[0],(String)info[1],(String)info[2],(Long)info[3],(String)info[4]);
                }
                case "details" -> {
                    var r=ctx.getDb().getById(Long.parseLong(a[1]));
                    if(r!=null)original.showProgressWindow(r.getId(),r.getFileName());
                }
                case "theme" -> theme(a[1]);
                case "classic" -> original.showAppWindow();
                case "clear" -> ((JButton)field(bar,"btnClear")).doClick(0);
                case "newMenu","contextMenu","sortMenu" -> {
                    for(Component c:((JPopupMenu)field(bar,a[0])).getComponents())
                        if(c instanceof JMenuItem item && a[1].equals(item.getName())){item.doClick(0);return;}
                    throw new IllegalArgumentException(a[1]);
                }
                case "row","menu" -> {
                    DbRecord r=ctx.getDb().getById(Long.parseLong(a[1]));
                    if(r==null)return;
                    var popup=new DownloadRowMenu(true).forRow(r,frame);
                    StringBuilder m=new StringBuilder("MENU\t"+a[1]);
                    for(Component c:popup.getComponents()) if(c instanceof JMenuItem item){
                        if(a.length>2 && a[2].equals(item.getName())){item.doClick(0);return;}
                        m.append("\t").append(item.getName()).append(" ").append(encode(item.getText()));
                    }
                    if(a.length==2)channel.println(m);else channel.println("ERROR\tAction unavailable for this download");
                }
            }
        }catch(Exception e){e.printStackTrace();channel.println("ERROR\t"+e.getClass().getSimpleName());}
    }
    public static void main(String[] args)throws Exception {
        System.setOut(System.err);
        AppMain.main(new String[]{"--minimized"});
        ctx=AppContext.INSTANCE;
        SwingUtilities.invokeAndWait(()->{
            try{
                frame=(JFrame)field(ctx.getApp(),"appWindow");
                bar=field(frame,"toolbar");
                theme(args[0]);bindProgress();
                Toolkit.getDefaultToolkit().addAWTEventListener(e->{
                    if(e.getID()==WindowEvent.WINDOW_OPENED){
                        Window w=((WindowEvent)e).getWindow();
                        style(w);
                        channel.println("OPEN\t"+w.getClass().getSimpleName());
                    }
                },AWTEvent.WINDOW_EVENT_MASK);
                new Timer(600,e->snapshot()).start();
                snapshot();
            }catch(Exception e){throw new RuntimeException(e);}
        });
        var reader=new BufferedReader(new InputStreamReader(System.in,StandardCharsets.UTF_8));
        for(String s;(s=reader.readLine())!=null;){
            String line=s;
            SwingUtilities.invokeLater(()->request(line));
        }
        connected=false;SwingUtilities.invokeLater(()->ctx.getApp().showAppWindow());
    }
}
