$d="D:\repo_github\n3-10a-sim2real-prelabel\bainhom\slide"; $a=New-Object -ComObject PowerPoint.Application
foreach($n in "Sim2Real_thumbnail_diagram","Sim2Real_slide_ban_cuoi"){ $p=$a.Presentations.Open("$d\$n.pptx",-1,0,0); $p.SaveAs("$d\_$n.pdf",32); $p.Close() }
if ($a.Presentations.Count -eq 0) { $a.Quit() }
