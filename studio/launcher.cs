using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Threading;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("明鉴 AI")]
[assembly: AssemblyProduct("明鉴 AI 桌面工作台")]
[assembly: AssemblyVersion("1.1.0.0")]

static class Launcher {
    static readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    static string url;
    static Process server;
    static bool closing;
    static DesktopWindow window;
    static void Open() {
        if(window.WindowState==FormWindowState.Minimized)window.WindowState=FormWindowState.Normal;
        window.Show();
        window.Activate();
    }
    static bool Ready() {
        try {
            var request = (HttpWebRequest)WebRequest.Create(url);
            request.Proxy = null;
            request.Timeout = request.ReadWriteTimeout = 500;
            request.AllowAutoRedirect = false;
            using (var response = request.GetResponse())
            using (var reader = new StreamReader(response.GetResponseStream()))
                return reader.ReadToEnd().Contains("MingJian Studio");
        } catch (WebException) { return false; }
    }
    static bool CheckAnalysis() {
        var request=(HttpWebRequest)WebRequest.Create(url+"api");
        request.Proxy=null;
        request.Method="POST";
        request.Headers["X-MJ"]="1";
        request.Timeout=request.ReadWriteTimeout=30000;
        byte[] body=System.Text.Encoding.UTF8.GetBytes(@"{""action"":""send"",""kind"":""分析"",""mode"":""营销自检"",""text"":""培训保过"",""version"":0,""cloud"":false}");
        request.ContentLength=body.Length;
        using(var stream=request.GetRequestStream())stream.Write(body,0,body.Length);
        using(var response=request.GetResponse())
        using(var reader=new StreamReader(response.GetResponseStream()))
            return reader.ReadToEnd().Contains("matchedText");
    }
    static void Start(string port, string data) {
        string python = Path.Combine(root, @"python\python.exe");
        foreach (var file in new[]{"python\\python.exe","node.exe","studio\\server.py","studio\\web\\index.html","local.py"})
            if (!File.Exists(Path.Combine(root,file)))
                throw new Exception("缺少 " + file + "。请把启动器放在完整的 MingJian-Portable 文件夹内。");
        Directory.CreateDirectory(data);
        url="http://127.0.0.1:"+port+"/";
        var psi=new ProcessStartInfo(python, "-X utf8 studio/server.py"){
            WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true
        };
        var env=psi.EnvironmentVariables;
        env["MJ_HOME"]=root;
        env["MJ_NEWS_PYTHON"]=python;
        env["MJ_PORT"]=port;
        env["MJ_DATA"]=data;
        env["PYTHONUTF8"]="1";
        env["PYTHONDONTWRITEBYTECODE"]="1";
        env["PATH"]=root+";"+Path.GetDirectoryName(python)+";"+Environment.SystemDirectory+";"+Environment.GetEnvironmentVariable("SystemRoot");
        server=Process.Start(psi);
        var watch=Stopwatch.StartNew();
        while (watch.ElapsedMilliseconds<30000) {
            if (server.WaitForExit(120)) throw new Exception("启动失败。请检查端口 "+port+" 是否已被占用，或运行同目录的环境自检.cmd。");
            if (Ready() && !server.WaitForExit(100)) return;
        }
        throw new Exception("服务未能在 30 秒内启动，请运行环境自检.cmd。");
    }
    [STAThread]
    static int Main(string[] args) {
        bool test=Array.IndexOf(args,"--self-test")>=0;
        bool created;
        Application.EnableVisualStyles();
        using(var reopen=new EventWaitHandle(false,EventResetMode.AutoReset,
                test?null:@"Local\MingJianPortable18778",out created)){
            if(!created && !test){reopen.Set();return 0;}
            string data=test?Path.Combine(Path.GetTempPath(),"mj-check-"+Guid.NewGuid().ToString("N")):Path.Combine(root,@"studio\runtime");
            try {
                Start(test?"18779":"18778",data);

                using(var icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath))
                using(var tray=new NotifyIcon())
                using(var menu=new ContextMenuStrip())
                using(var timer=new System.Windows.Forms.Timer()){
                    tray.Icon=icon;
                    tray.Text="明鉴 AI · 双击打开工作台";
                    tray.DoubleClick+=delegate{Open();};
                    menu.Items.Add("打开工作台",null,delegate{Open();});
                    menu.Items.Add("退出明鉴 AI",null,delegate{
                        if(MessageBox.Show("退出会中断正在进行的核验。确定退出吗？","明鉴 AI",MessageBoxButtons.OKCancel)==DialogResult.OK){
                            closing=true;Application.Exit();
                        }
                    });
                    tray.ContextMenuStrip=menu;
                    window=new DesktopWindow(url,icon,test);
                    tray.Visible=!test;
                    timer.Interval=350;
                    timer.Tick+=delegate{
                        if(closing)return;
                        if(server.HasExited){
                            closing=true;MessageBox.Show("本地服务已停止，请重新打开明鉴 AI。","明鉴 AI");Application.Exit();
                        } else if(reopen.WaitOne(0))Open();
                    };
                    timer.Start();
                    window.FormClosing+=(sender,e)=>{
                        if(!test && !closing && e.CloseReason==CloseReason.UserClosing)
                            e.Cancel=MessageBox.Show("退出会中断正在进行的核验。确定退出吗？","明鉴 AI",MessageBoxButtons.OKCancel)!=DialogResult.OK;
                    };
                    if(test){
                        if(!CheckAnalysis())return 2;
                        window.LoadTest();
                        Application.Run();
                    } else Application.Run(window);
                    tray.Visible=false;
                    window.Dispose();
                    return window.Result;
                }
            }catch(Exception ex){
                if(!test)MessageBox.Show(ex.Message,"明鉴 AI",MessageBoxButtons.OK,MessageBoxIcon.Error);
                return 1;
            }finally{
                if(server!=null){
                    try{if(!server.HasExited){server.Kill();server.WaitForExit(5000);}}catch(InvalidOperationException){}
                    server.Dispose();
                }
                if(test && Directory.Exists(data)){
                    string db=Path.Combine(data,"sessions.db");
                    if(File.Exists(db))File.Delete(db);
                    if(Directory.GetFileSystemEntries(data).Length==0)Directory.Delete(data);
                }
            }
        }
    }
}
