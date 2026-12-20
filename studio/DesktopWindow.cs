using System;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;
using Microsoft.Web.WebView2.WinForms;

sealed class DesktopWindow : Form {
    readonly WebView2 view=new WebView2();
    readonly string home;
    readonly bool testing;
    readonly Timer deadline=new Timer {Interval=30000};
    public int Result;

    public DesktopWindow(string url,Icon logo,bool test) {
        testing=test;
        home=url;
        Text="明鉴 AI   ·   智能核验工作台";
        Icon=logo;
        MinimumSize=new Size(730,520);
        Size=new Size(1360,900);
        StartPosition=FormStartPosition.CenterScreen;
        WindowState=FormWindowState.Maximized;
        view.Dock=DockStyle.Fill;
        view.CreationProperties=new CoreWebView2CreationProperties{
            UserDataFolder=System.IO.Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "MingJianAI",test?"TestView":"WorkspaceView")
        };
        Controls.Add(view);
        Shown+=delegate{LoadWorkspace();};
        deadline.Tick+=delegate{Finish(7);};
        Disposed+=delegate{deadline.Dispose();};
    }
    public void LoadTest(){
        var parentHandle=Handle;
        var handle=view.Handle;
        BeginInvoke(new Action(LoadWorkspace));
    }
    void Finish(int result){
        deadline.Stop();
        Result=result;
        if(testing)Application.ExitThread();
        else if(result!=0){
            MessageBox.Show("工作台加载失败，请检查 Edge WebView2 运行时。也可用启动明鉴.cmd 打开浏览器版。","明鉴 AI");
            Application.ExitThread();
        }
    }
    static void External(string target){
        Uri link;
        if(!Uri.TryCreate(target,UriKind.Absolute,out link) ||
            (link.Scheme!=Uri.UriSchemeHttp && link.Scheme!=Uri.UriSchemeHttps))return;
        try{Process.Start(new ProcessStartInfo(link.AbsoluteUri){UseShellExecute=true});}
        catch{MessageBox.Show("无法打开外部链接。","明鉴 AI");}
    }
    async void LoadWorkspace(){
        deadline.Start();
        try{
            await view.EnsureCoreWebView2Async(null);
            if(IsDisposed)return;
            var web=view.CoreWebView2;
            web.Settings.IsStatusBarEnabled=false;
            web.NewWindowRequested+=(sender,e)=>{
                e.Handled=true;
                if(e.IsUserInitiated)External(e.Uri);
            };
            web.NavigationStarting+=(sender,e)=>{
                if(!e.Uri.StartsWith(home,StringComparison.OrdinalIgnoreCase) &&
                   !e.Uri.StartsWith("blob:"+home,StringComparison.OrdinalIgnoreCase)){
                    e.Cancel=true;
                    if(e.IsUserInitiated)External(e.Uri);
                }
            };
            web.NavigationCompleted+=async (sender,e)=>{
                if(!deadline.Enabled)return;
                if(!e.IsSuccess){Finish(4);return;}
                try {
                    var ok=await web.ExecuteScriptAsync("Boolean(document.querySelector('#composer') && typeof send==='function')");
                    Finish(ok=="true"?0:5);
                } catch{Finish(6);}
            };
            web.Navigate(home+"?ui="+DateTime.UtcNow.Ticks);
        }catch{if(!IsDisposed)Finish(3);}
    }
}
