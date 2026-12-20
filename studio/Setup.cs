using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
[assembly: AssemblyTitle("明鉴 AI 安装向导")]
[assembly: AssemblyVersion("1.1.0.0")]

class Setup : Form {
    static readonly string root=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string target=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","MingJianAI");
    static readonly string exe="明鉴AI.exe";
    readonly Label title=new Label(),detail=new Label(),status=new Label();
    readonly Button next=new Button(),cancel=new Button();
    readonly CheckBox desktop=new CheckBox();
    readonly ProgressBar progress=new ProgressBar();
    bool running,installed;
    string app;
    static IEnumerable<string> Files(string dir) {
        foreach(var entry in Directory.EnumerateFileSystemEntries(dir)){
            var attr=File.GetAttributes(entry);
            if((attr&FileAttributes.ReparsePoint)!=0)continue;
            string path=entry.Substring(root.Length);
            if((attr&FileAttributes.Directory)!=0){
                if(Path.GetFileName(entry)=="__pycache__" || path.Equals(@"studio\runtime",StringComparison.OrdinalIgnoreCase))continue;
                if(dir==root && !new[]{"studio","cpu","python","models","src","scripts"}.Contains(path))continue;
                foreach(string f in Files(entry))yield return f;
            }else if(dir!=root || new[]{exe,"使用说明.md","环境自检.cmd","启动明鉴.cmd","local.py","node.exe",".mj-portable",
                "WebView2-LICENSE.txt","WebView2-NOTICE.txt","WebView2Loader.dll","Microsoft.Web.WebView2.WinForms.dll","Microsoft.Web.WebView2.Core.dll"}.Contains(path)){
                yield return path;
            }
        }
    }
    static void Shortcut(string file,string destination){
        if(File.Exists(file))throw new IOException("已有同名快捷方式，已保留原文件。");
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        dynamic link=shell.CreateShortcut(file);
        link.TargetPath=Path.Combine(destination,exe);
        link.WorkingDirectory=destination;
        link.IconLocation=link.TargetPath+",0";
        link.Save();
    }
#if SINGLE
    static string[] Extract(string destination,Action<int> update){
        using(var stream=File.OpenRead(Application.ExecutablePath)){
            stream.Position=Package.Offset;
            using(var sha=System.Security.Cryptography.SHA256.Create()){
                string hash=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
                if(hash!=Package.Digest)throw new InvalidDataException("安装文件校验失败，请重新复制完整文件。");
            }
            stream.Position=0;
            using(var zip=new System.IO.Compression.ZipArchive(stream,System.IO.Compression.ZipArchiveMode.Read)){
                long size=zip.Entries.Sum(f=>f.Length);
                if(new DriveInfo(Path.GetPathRoot(destination)).AvailableFreeSpace<size+256L*1024*1024)
                    throw new IOException("磁盘空间不足，建议预留 4.5 GB。");
                string stage=destination+".partial-"+Guid.NewGuid().ToString("N").Substring(0,8);
                var paths=new List<string>();
                long done=0;
                int last=-1;
                byte[] buffer=new byte[1024*1024];
                foreach(var entry in zip.Entries){
                    string dst=Path.GetFullPath(Path.Combine(stage,entry.FullName));
                    if(!dst.StartsWith(stage+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase) ||
                       entry.FullName.Contains(":") || entry.FullName.StartsWith("studio/runtime/",StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("安装包包含无效路径。");
                    Directory.CreateDirectory(Path.GetDirectoryName(dst));
                    using(var input=entry.Open())
                    using(var output=new FileStream(dst,FileMode.CreateNew,FileAccess.Write)){
                        int count;
                        while((count=input.Read(buffer,0,buffer.Length))>0){
                            output.Write(buffer,0,count);
                            done+=count;
                            int percent=(int)(100*done/size);
                            if(percent!=last){last=percent;update(percent);}
                        }
                        if(output.Length!=entry.Length)throw new InvalidDataException("文件长度异常。");
                    }
                    paths.Add(entry.FullName);
                }
                Directory.Move(stage,destination);
                return paths.ToArray();
            }
        }
    }
#endif
    static string[] CopyFiles(string destination,Action<int> update){
        if(Directory.Exists(destination)||File.Exists(destination))
            throw new IOException("安装位置已存在。为保留已有程序和会话，请先检查该目录。");
#if SINGLE
        return Extract(destination,update);
#else
        if(destination.StartsWith(root,StringComparison.OrdinalIgnoreCase))throw new IOException("不能安装到源文件夹内。");
        var files=Files(root).ToArray();
        foreach(string f in new[]{exe,@"studio\server.py",@"python\python.exe",@"models\qwen.gguf","node.exe","WebView2Loader.dll","Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll"})
            if(!files.Contains(f))throw new IOException("缺少 "+f+"，请从完整便携目录运行安装程序。");
        long size=files.Sum(f=>new FileInfo(Path.Combine(root,f)).Length);
        if(new DriveInfo(Path.GetPathRoot(destination)).AvailableFreeSpace<size+256L*1024*1024)throw new IOException("可用空间不足，请至少留出 4.5 GB。");
        string stage=destination+".partial-"+Guid.NewGuid().ToString("N").Substring(0,8);
        long done=0;
        int last=-1;
        foreach(var f in files){
            string src=Path.Combine(root,f),dst=Path.Combine(stage,f);
            Directory.CreateDirectory(Path.GetDirectoryName(dst));
            File.Copy(src,dst,false);
            done+=new FileInfo(dst).Length;
            int percent=(int)(100*done/size);
            if(percent!=last){last=percent;update(percent);}
        }
        Directory.Move(stage,destination);
        return files;
#endif
    }
    Setup(){
        Text="明鉴 AI  ·  安装向导";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition=FormStartPosition.CenterScreen;
        FormBorderStyle=FormBorderStyle.FixedDialog;
        MaximizeBox=false;
        Font=new Font("Microsoft YaHei UI",10);
        BackColor=Color.White;
        ForeColor=Color.FromArgb(30,47,79);
        ClientSize=new Size(590,345);
        title.SetBounds(30,24,530,44);
        title.Font=new Font(Font.FontFamily,19,FontStyle.Bold);
        title.Text="安装明鉴 AI 工作台";
        detail.SetBounds(32,84,525,86);
        detail.Text="仅为当前用户安装，建议预留 4.5 GB 空间。不会复制会话记录。\n\n"+target;
        desktop.SetBounds(32,170,420,32);
        desktop.Text="创建桌面快捷方式";
        desktop.Checked=true;
        progress.SetBounds(32,211,525,8);
        status.SetBounds(32,228,525,46);
        status.Text="需要 Windows x64 和 Microsoft Edge WebView2 运行时。";
        cancel.SetBounds(306,282,110,38);
        next.SetBounds(430,282,128,38);
        cancel.Text="取消";
        next.Text="开始安装";
        next.FlatStyle=FlatStyle.Flat;
        next.BackColor=Color.FromArgb(53,86,215);
        next.ForeColor=Color.White;
        Controls.AddRange(new Control[]{title,detail,desktop,progress,status,cancel,next});
        cancel.Click+=delegate{Close();};
        FormClosing+=(s,e)=>{if(running)e.Cancel=true;};
        next.Click+=Install;
        if(File.Exists(Path.Combine(target,exe))){
            title.Text="已安装明鉴 AI";
            status.Text="将打开已有工作台，保留本地记录。";
            Finish(target);
        }
    }
    void Finish(string dest){
        installed=true;app=Path.Combine(dest,exe);
        desktop.Visible=false;next.Text="打开明鉴 AI";cancel.Text="关闭";
    }
    async void Install(object sender,EventArgs args){
        if(installed){Process.Start(app);Close();return;}
        running=true;
        desktop.Enabled=next.Enabled=cancel.Enabled=false;
        try{
            title.Text="正在安装";
            status.Text="正在检查程序和模型文件…";
            await Task.Run(()=>CopyFiles(target,n=>BeginInvoke(new Action(()=>{progress.Value=n;status.Text="复制应用与本地模型   "+n+"%";}))));
            title.Text="安装完成";
            Finish(target);
            status.Text="可以从安装目录打开明鉴 AI。";
            if(desktop.Checked){
                try{
                    Shortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"明鉴 AI.lnk"),target);
                    status.Text="已创建桌面快捷方式。";
                }catch(Exception ex){MessageBox.Show("程序已安装。快捷方式未创建。"+ex.Message);}
            }
        }catch(Exception ex){title.Text="安装未完成";status.Text=ex.Message;}
        finally{running=false;desktop.Enabled=next.Enabled=cancel.Enabled=true;}
    }
    [STAThread] static int Main(string[] args){
        Application.EnableVisualStyles();
        if(args.Length==1 && args[0]=="--self-test"){
            try{
                using(var form=new Setup()){

                    string copy=Path.Combine(Path.GetTempPath(),"mj-install-"+Guid.NewGuid().ToString("N").Substring(0,8));
                    var copied=CopyFiles(copy,delegate(int value){});
                    if(!copied.Contains(exe))return 2;
                    string link=Path.Combine(copy,"check.lnk");
                    Shortcut(link,copy);
                    File.Delete(link);
                    using(var child=Process.Start(new ProcessStartInfo(Path.Combine(copy,exe),"--self-test"){WorkingDirectory=copy,UseShellExecute=false})){
                        child.WaitForExit();
                        if(child.ExitCode!=0)return 3;
                    }
                    foreach(string f in copied){
                        string dest=Path.Combine(copy,f);
                        if(File.Exists(dest))File.Delete(dest);
                    }
                    foreach(string d in Directory.GetDirectories(copy,"*",SearchOption.AllDirectories).OrderByDescending(d=>d.Length)){
                        if(Directory.GetFileSystemEntries(d).Length==0)Directory.Delete(d);
                    }
                    if(Directory.GetFileSystemEntries(copy).Length==0)Directory.Delete(copy);
                }
                return 0;
            }catch(Exception ex){Console.Error.WriteLine(ex);return 1;}
        }
        Application.Run(new Setup());
        return 0;
    }
}
