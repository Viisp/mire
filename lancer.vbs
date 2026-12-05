' Lance l'app sans fenetre de console. A placer a cote de main.py ; utilise le venv .venv du projet.
' Les arguments recus (ex. --cache) sont transmis a main.py.
Set sh = CreateObject("WScript.Shell")
dir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
args = ""
For i = 0 To WScript.Arguments.Count - 1
    args = args & " " & WScript.Arguments(i)
Next
sh.CurrentDirectory = dir
sh.Run """" & dir & "\.venv\Scripts\pythonw.exe"" """ & dir & "\main.py""" & args, 0, False
