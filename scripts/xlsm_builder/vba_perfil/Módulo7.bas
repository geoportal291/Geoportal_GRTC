Attribute VB_Name = "Módulo7"
Option Explicit

Sub ExportarPNG_Seleccion_V7()

On Error GoTo Cancelado
    Dim acadApp As Object
    Dim doc As Object
    Dim layModel As Object
    Dim P1 As Variant
    Dim minPt(0 To 1) As Double
    Dim maxPt(0 To 1) As Double
    Dim numIteraciones As Long
    Dim numIni As Integer
    Dim i As Long
    Dim xOffset As Double
    Dim yOffset As Double
    Dim lay As AcadLayout
    Dim NombreArchivo As String
    Dim carpetaTemp As String
    Dim carpetaXLSM As String
    Dim carpetaEstratos As String
    Dim carpetaProc As String
    
    ' ============================== ' CONECTAR AUTOCAD ' ==============================
    Set acadApp = GetObject(, "AutoCAD.Application")
    Set doc = acadApp.ActiveDocument

    ' ============================== ' SELECCIÓN DE PUNTO INFERIOR IZQUIERDO ' ==============================
    P1 = doc.Utility.GetPoint(, vbCrLf & "Punto inferior izquierdo (solo uno): ")
    minPt(0) = P1(0)
    minPt(1) = P1(1)

    ' ============================== ' CANTIDAD DE ITERACIONES ' ==============================
    Dim inputStr As String
    Dim InputInicial As String
    
    'inputStr = doc.Utility.GetString(True, vbCrLf & "Ingrese la cantidad de iteraciones (deje vacío para 1):")
    'InputInicial = doc.Utility.GetString(True, vbCrLf & "Ingrese el Número inicial")
    inputStr = PedirEntero( _
                    doc, _
                    "Ingrese la cantidad de iteraciones:", _
                    1)
    InputInicial = PedirEntero( _
                    doc, _
                    "Ingrese el Número inicial:", _
                    1)
                    

    
    numIteraciones = inputStr
    numIni = InputInicial


    ' ============================== ' CONFIGURACIÓN DE PLOT ' ==============================
    Set lay = doc.ActiveLayout
    With lay
        .ConfigName = "PublishToWeb PNG.pc3"
        .PlotType = acWindow
        .UseStandardScale = True
        .StandardScale = acScaleToFit
        .CenterPlot = True
        .PlotWithPlotStyles = True
        .StyleSheet = "acad.ctb"
    End With

    doc.SetVariable "BACKGROUNDPLOT", 0

    ' ============================== ' COMPROBAR Y CREAR CARPETA TEMP ' ==============================
    carpetaTemp = "C:\Temporal\"
    PurgarCarpeta carpetaTemp
        
    If Len(Dir(carpetaTemp, vbDirectory)) = 0 Then
        MkDir carpetaTemp
    End If
    

    
    ' ============================== ' ITERAR EXPORTACIÓN ' ==============================
    For i = 1 To numIteraciones
        ' Calcular desplazamientos horizontales y verticales
        xOffset = (i - 1) * 30 ' 30 unidades en horizontal
        yOffset = (i - 1) * 150 ' 150 unidades en vertical

        ' Definir el punto máximo de la ventana de exportación
        minPt(0) = P1(0) + xOffset
        minPt(1) = P1(1)
        
        ' Definir el punto máximo de la ventana de exportación
        maxPt(0) = minPt(0) + 30 ' Definir un ancho fijo (ajustar según sea necesario)
        maxPt(1) = minPt(1) - 150 ' Definir una altura fija (ajustar según sea necesario)

        ' Establecer la ventana de exportación con los desplazamientos aplicados
        lay.SetWindowToPlot minPt, maxPt

        ' Nombre del archivo iterativo
        NombreArchivo = carpetaTemp & "C-" & i + (numIni - 1) & ".png"

        ' Exportar imagen
        doc.Plot.PlotToFile NombreArchivo, lay.ConfigName

    Next i
    ' ============================== ' OBTENER LA UBICACIÓN DEL ARCHIVO XLSM ' ==============================
    ' Obtenemos el directorio del archivo .xlsm donde se ejecuta el código
    carpetaXLSM = ThisWorkbook.Path

    ' ============================== ' CREAR CARPETA "PROCESADOS" EN LA UBICACIÓN DEL XLSM ' ==============================
    carpetaProc = carpetaXLSM & "\CALICATA-PERFIL\"
    If Len(Dir(carpetaProc, vbDirectory)) = 0 Then
        MkDir carpetaProc
    End If
    
    ' ============================== ' CREAR CARPETA PARA LOS ARCHIVOS DE "ESTRATOS" ' ==============================
    'carpetaEstratos = carpetaTemp & "Estratos\"
    'If Len(Dir(carpetaEstratos, vbDirectory)) = 0 Then
    '    MkDir carpetaEstratos
    'End If

    ' ============================== ' ROTAR Y CORTAR IMÁGENES ' ==============================
    For i = 1 To numIteraciones
        ' Rotar imagen
        Call RotarPNG_90(carpetaTemp & "C-" & i + (numIni - 1) & ".png", carpetaTemp & "C-" & i + (numIni - 1) & "_ROT.png")
    Next i
    
    Dim NroActual As Long
    
    For i = 1 To numIteraciones
    
        NroActual = numIni + i - 1
    
        Call RecortarPNG( _
            carpetaTemp & "C-" & NroActual & "_ROT.png", _
            carpetaProc & "C-" & NroActual & ".jpg")
    
    Next i
    
    For i = 1 To numIteraciones
    
        NroActual = numIni + i - 1
    
        Call RecortarPNG( _
            carpetaTemp & "C-" & NroActual & "_ROT.png", _
            carpetaProc & "C-" & NroActual & ".jpg")
    
    Next i
    
    'PurgarCarpeta carpetaTemp
    'MsgBox "Exportación completa"
    ' Abrir carpeta en el Explorador
    Shell "explorer.exe """ & carpetaProc & """", vbNormalFocus
    'PurgarCarpeta carpetaTemp
     Exit Sub

Cancelado:

    ' Si el usuario presiona ESC,
    ' salir sin mostrar errores.
    Exit Sub

End Sub

' ============================== ' FUNCIONES PARA ROTAR Y RECORTAR ' ==============================
Sub RotarPNG_90(rutaIn As String, rutaOut As String)
    Dim cmd As String
    cmd = "powershell -command ""Add-Type -AssemblyName System.Drawing; " & _
    "$img=[System.Drawing.Image]::FromFile('" & rutaIn & "'); " & _
    "$img.RotateFlip([System.Drawing.RotateFlipType]::Rotate270FlipNone); " & _
    "$img.Save('" & rutaOut & "', [System.Drawing.Imaging.ImageFormat]::Png); " & _
    "$img.Dispose()"""
    Shell cmd, vbHide
End Sub

Sub RecortarPNG(rutaIn As String, rutaOut As String)
    Dim ps As String
    Dim sh As Object
    
    ' Reemplaza estos valores de $x1, $x2 por los valores que realmente necesites
    Dim x1 As Long, x2 As Long, y1 As Long, y2 As Long
    x1 = 479 ' Rango X de inicio para el recorte
    x2 = 801 ' Rango X de fin para el recorte
    y1 = 0   ' Rango Y de inicio (puedes ajustarlo según sea necesario)

    ' Definir el valor de y2 como la altura total de la imagen
    ps = "Add-Type -AssemblyName System.Drawing; " & _
        "$img=[System.Drawing.Image]::FromFile('" & rutaIn & "'); " & _
        "$w=$img.Width; $h=$img.Height; " & _
        "$x1=" & x1 & "; $x2=" & x2 & "; $y1=" & y1 & "; " & _
        "$y2=$h; " & _
    "if($x1 -lt 0){$x1=0}; " & _
    "if($x2 -gt $w){$x2=$w}; " & _
    "if($y1 -lt 0){$y1=0}; " & _
    "if($y2 -gt $h){$y2=$h}; " & _
    "if($x2 -le $x1){ throw 'Rango X invalido' }; " & _
    "if($y2 -le $y1){ throw 'Rango Y invalido' }; " & _
        "$cropW=$x2-$x1; $cropH=$y2-$y1; " & _
        "$bmp=New-Object System.Drawing.Bitmap $cropW,$cropH; " & _
        "$g=[System.Drawing.Graphics]::FromImage($bmp); " & _
        "$g.Clear([System.Drawing.Color]::White); " & _
        "$dest=New-Object System.Drawing.RectangleF 0,0,$cropW,$cropH; " & _
        "$src=New-Object System.Drawing.RectangleF $x1,$y1,$cropW,$cropH; " & _
        "$g.DrawImage($img,$dest,$src,[System.Drawing.GraphicsUnit]::Pixel); " & _
        "$g.Dispose(); $img.Dispose(); " & _
        "$bmp.Save('" & rutaOut & "',[System.Drawing.Imaging.ImageFormat]::Png); " & _
        "$bmp.Dispose();"
    
    ' Ejecutar el comando de PowerShell
    Set sh = CreateObject("WScript.Shell")
    sh.Run "powershell -command " & Chr(34) & ps & Chr(34), 0, True
End Sub

Sub PurgarCarpeta(Ruta As String)
Dim sh As Object
    Set sh = CreateObject("WScript.Shell")
    sh.Run "cmd /c del /q """ & Ruta & "*.*""", 0, True
End Sub

Public Function PedirEntero( _
            ByVal acadDoc As AcadDocument, _
            ByVal Mensaje As String, _
            Optional ByVal ValorDefecto As Long = 1, _
            Optional ByVal ValorMinimo As Long = 1) As Long

    Dim Resp As String

    On Error Resume Next

    Resp = acadDoc.Utility.GetString( _
                False, _
                vbCrLf & Mensaje & _
                " <" & ValorDefecto & ">: ")

    If Err.Number <> 0 Then
        Err.Raise Err.Number
    End If

    On Error GoTo 0

    Resp = Trim$(Resp)

    If Resp = "" Then

        PedirEntero = ValorDefecto

    ElseIf Not IsNumeric(Resp) Then

        PedirEntero = ValorDefecto

    Else

        PedirEntero = CLng(Resp)

        If PedirEntero < ValorMinimo Then
            PedirEntero = ValorDefecto
        End If

    End If

End Function


