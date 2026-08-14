$p = Start-Process -FilePath 'pythonw.exe' -ArgumentList 'run_server.py' -WorkingDirectory 'c:\Users\saimo\Desktop\resume-analyzer' -WindowStyle Hidden -PassThru
$p.Id | Out-File -FilePath 'server.pid' -Encoding ascii
Write-Output ('Server started with PID: ' + $p.Id)