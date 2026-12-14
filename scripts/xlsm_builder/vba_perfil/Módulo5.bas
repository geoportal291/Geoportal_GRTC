Attribute VB_Name = "Módulo5"
Option Explicit

Private DicFotos As Object
Private DicPerfil As Object
Private DicBDPR As Object

Private Const HOJA_RESUMEN As String = "Resumen"
Private Const HOJA_REGISTRO As String = "Registro"
Private Const HOJA_BD As String = "BD_PR"

Private Const CELDA_CODIGO As String = "F2"

Private Const IMG_A As String = "IMG_A"
Private Const IMG_B As String = "IMG_B"
Private Const IMG_C As String = "IMG_C"

Public Sub ExportarITERATIVO( _
            ByVal codigo As String, _
            ByVal NroCalicata As Long)

    Static DicInicializado As Boolean

    Dim wsRegistro As Worksheet
    Dim wsControl As Worksheet

    Dim RutaBase As String
    Dim rutaFotos As String
    Dim RutaCalicatas As String
    Dim RutaPDF As String
    Dim RutaXLSX As String

    Dim Progresiva As String
    Dim NombreArchivo As String

    On Error GoTo Salir

    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Application.DisplayAlerts = False
    Application.Calculation = xlCalculationManual

    Set wsRegistro = Worksheets(HOJA_REGISTRO)

    RutaBase = ThisWorkbook.Path

    rutaFotos = RutaBase & "\CALICATA-FOTOS"
    RutaCalicatas = RutaBase & "\CALICATA-PERFIL"
    RutaPDF = RutaBase & "\PDF"
    RutaXLSX = RutaBase & "\XLSX"

    CrearCarpetaSiNoExiste RutaPDF
    CrearCarpetaSiNoExiste RutaXLSX

    '=========================================
    ' INDEXAR SOLO UNA VEZ
    '=========================================
    If Not DicInicializado Then

        Set DicFotos = IndexarFotos(rutaFotos)
        Set DicPerfil = IndexarFotos(RutaCalicatas, "C")
        
        Set wsControl = CrearHojaControl

        DicInicializado = True

    Else

        Set wsControl = Worksheets("CONTROL_GENERACION")

    End If

    '=========================================
    ' CARGAR CODIGO EN REGISTRO
    '=========================================
    wsRegistro.Range(CELDA_CODIGO).Value = codigo

    Application.Calculate

    '=========================================
    ' OBTENER PROGRESIVA
    '=========================================
    Progresiva = ObtenerProgresiva(codigo)

    '=========================================
    ' NOMBRE ARCHIVO
    '=========================================
    NombreArchivo = _
        "CU104 - KM " & _
        Progresiva & _
        " - C-" & _
        NroCalicata
        
    '=========================================
    ' DIBUJAR ESTRATOS
    '=========================================
    Call DibujarEstratos(NroCalicata)

    '=========================================
    ' EXPORTAR
    '=========================================
    ProcesarCalicata _
        wsRegistro, _
        RutaPDF, _
        RutaXLSX, _
        NombreArchivo, _
        NroCalicata, _
        wsControl
        



    

Salir:

    EliminarImagenes wsRegistro

    Application.Calculation = xlCalculationAutomatic
    Application.EnableEvents = True
    Application.DisplayAlerts = True
    Application.ScreenUpdating = True

End Sub

Private Function ObtenerProgresiva( _
                    ByVal codigo As String) As String

    Dim ws As Worksheet
    Dim UltFila As Long
    Dim i As Long

    Set ws = Worksheets("BD_PR_PE")

    UltFila = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row

    For i = 2 To UltFila

        If Trim(ws.Cells(i, "A").Value) = Trim(codigo) Then

            ObtenerProgresiva = ws.Cells(i, "D").Value

            Exit Function

        End If

    Next i

End Function

Public Sub GenerarFichas()

    Dim wsResumen As Worksheet
    Dim wsRegistro As Worksheet
    Dim wsControl As Worksheet

    Dim RutaBase As String
    Dim rutaFotos As String
    Dim RutaPDF As String
    Dim RutaXLSX As String

    Dim fila As Long

    Dim CalActual As Long
    Dim CalAnterior As Long

    Dim codigo As String
    Dim Progresiva As String

    Dim NombreArchivo As String

    On Error GoTo Salir

    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Application.DisplayAlerts = False
    Application.Calculation = xlCalculationManual

    Set wsResumen = Worksheets(HOJA_RESUMEN)
    Set wsRegistro = Worksheets(HOJA_REGISTRO)

    RutaBase = ThisWorkbook.Path

    rutaFotos = RutaBase & "\CALICATA-FOTOS"
    RutaPDF = RutaBase & "\PDF"
    RutaXLSX = RutaBase & "\XLSX"

    CrearCarpetaSiNoExiste RutaPDF
    CrearCarpetaSiNoExiste RutaXLSX

    Set DicFotos = IndexarFotos(rutaFotos)

    Set DicBDPR = IndexarBDPR

    Set wsControl = CrearHojaControl

    CalAnterior = -1

    fila = 10

    Do While Trim(wsResumen.Cells(fila, "C").Value) <> ""

        CalActual = CLng(wsResumen.Cells(fila, "C").Value)

        If CalActual <> CalAnterior Then

            CalAnterior = CalActual

            If DicBDPR.Exists(CStr(CalActual)) Then

                codigo = DicBDPR(CStr(CalActual))(0)
                Progresiva = DicBDPR(CStr(CalActual))(1)

                wsRegistro.Range(CELDA_CODIGO).Value = codigo

                Application.Calculate

                NombreArchivo = _
                    "CU104 - KM " & _
                    Progresiva & _
                    " - C-" & _
                    CalActual

                ProcesarCalicata _
                    wsRegistro, _
                    RutaPDF, _
                    RutaXLSX, _
                    NombreArchivo, _
                    CalActual, _
                    wsControl

            End If

        End If

        fila = fila + 1

    Loop

Salir:

    EliminarImagenes wsRegistro

    Application.Calculation = xlCalculationAutomatic
    Application.EnableEvents = True
    Application.DisplayAlerts = True
    Application.ScreenUpdating = True
    
    LimpiarTODO wsRegistro
    
    MsgBox "Proceso terminado.", vbInformation

End Sub

Private Function IndexarBDPR() As Object

    Dim Dic As Object
    Dim ws As Worksheet

    Dim fila As Long
    Dim UltFila As Long

    Dim Datos(1) As Variant

    Set Dic = CreateObject("Scripting.Dictionary")

    Set ws = Worksheets(HOJA_BD)

    UltFila = ws.Cells(ws.Rows.Count, "G").End(xlUp).Row

    For fila = 2 To UltFila

        If Trim(ws.Cells(fila, "G").Value) <> "" Then

            Datos(0) = ws.Cells(fila, "A").Value
            Datos(1) = ws.Cells(fila, "D").Value

            Dic(CStr(ws.Cells(fila, "G").Value)) = Datos

        End If

    Next fila

    Set IndexarBDPR = Dic

End Function

Private Function IndexarFotos(ByVal rutaFotos As String, Optional ByVal TipoBase As String = "") As Object

    Dim Dic As Object
    Dim Archivo As String

    Dim Nro As Long
    Dim Tipo As String

    Set Dic = CreateObject("Scripting.Dictionary")

    Archivo = Dir(rutaFotos & "\*.*")

    Do While Archivo <> ""

        ObtenerDatosFoto Archivo, Nro, Tipo, TipoBase

        If Nro > 0 Then

            ' si no detecta tipo, usa el de carpeta
            If Tipo = "" And TipoBase <> "" Then Tipo = TipoBase

            Dic(CStr(Nro) & "_" & Tipo) = rutaFotos & "\" & Archivo

        End If

        Archivo = Dir

    Loop

    Set IndexarFotos = Dic

End Function

Private Sub ObtenerDatosFoto( _
            ByVal Archivo As String, _
            ByRef Nro As Long, _
            ByRef Tipo As String, _
            Optional ByVal TipoBase As String = "")

    Dim Nombre As String
    Dim partes() As String
    Dim i As Long

    Nombre = UCase(Archivo)
    Nombre = Left(Nombre, InStrRev(Nombre, ".") - 1)

    '===========================
    ' LIMPIEZA
    '===========================
    Nombre = Replace(Nombre, "C-", "")
    Nombre = Replace(Nombre, "CALICATA", "")
    Nombre = Trim(Nombre)

    partes = Split(Nombre, " ")

    '===========================
    ' NÚMERO
    '===========================
    For i = LBound(partes) To UBound(partes)
        If IsNumeric(partes(i)) Then
            Nro = CLng(partes(i))
            Exit For
        End If
    Next i

    '===========================
    ' TIPO (DETECTADO)
    '===========================
    Tipo = ""

    If InStr(Nombre, "PERFIL") > 0 Then
        Tipo = "C"
    ElseIf InStr(Nombre, "A") > 0 Then
        Tipo = "A"
    ElseIf InStr(Nombre, "B") > 0 Then
        Tipo = "B"
    End If

End Sub

Private Sub ProcesarCalicata( _
            ByVal ws As Worksheet, _
            ByVal RutaPDF As String, _
            ByVal RutaXLSX As String, _
            ByVal NombreArchivo As String, _
            ByVal NroCalicata As Long, _
            ByVal wsControl As Worksheet)

    Dim FotoA As String
    Dim FotoB As String
    Dim FotoC As String

    Dim wbNew As Workbook
    Dim links As Variant
    Dim i As Long

    EliminarImagenes ws

    '=========================
    ' FOTOS
    '=========================
    If DicFotos.Exists(NroCalicata & "_A") Then
        FotoA = DicFotos(NroCalicata & "_A")
    End If

    If DicFotos.Exists(NroCalicata & "_B") Then
        FotoB = DicFotos(NroCalicata & "_B")
    End If

    If DicPerfil.Exists(NroCalicata & "_C") Then
        FotoC = DicPerfil(NroCalicata & "_C")
    End If

    '=========================
    ' INSERTAR IMÁGENES
    '=========================
    If FotoA <> "" Then
        InsertarImagenEnMarco ws, FotoA, ws.Range("A48:S65"), IMG_A
    End If

    If FotoB <> "" Then
        InsertarImagenEnMarco ws, FotoB, ws.Range("T48:Y65"), IMG_B
    End If

    If FotoC <> "" Then
        InsertarImagenEnMarco ws, FotoC, ws.Range("K15:L44"), IMG_C
    End If

    '=========================
    ' EXPORTAR PDF
    '=========================
    ws.ExportAsFixedFormat _
        Type:=xlTypePDF, _
        Filename:=RutaPDF & "\" & NombreArchivo & ".pdf", _
        Quality:=xlQualityStandard

    '=========================
    ' COPIA LIMPIA
    '=========================
    ws.Copy
    Set wbNew = ActiveWorkbook

    '=========================
    ' ROMPER VÍNCULOS
    '=========================
    links = wbNew.LinkSources(Type:=xlLinkTypeExcelLinks)

    If Not IsEmpty(links) Then
        For i = LBound(links) To UBound(links)
            wbNew.BreakLink Name:=links(i), Type:=xlLinkTypeExcelLinks
        Next i
    End If

    '=========================
    ' GUARDAR
    '=========================
    wbNew.SaveAs _
        RutaXLSX & "\" & NombreArchivo & ".xlsx", _
        xlOpenXMLWorkbook

    wbNew.Close False

    '=========================
    ' CONTROL
    '=========================
    RegistrarControl _
        wsControl, _
        NroCalicata, _
        FotoA <> "", _
        FotoB <> "", _
        FotoC <> "", _
        True, _
        True, _
        "OK", _
        "Generado correctamente"

    EliminarImagenes ws

End Sub

Public Sub ImpreseionCalicata( _
            ByVal ws As Worksheet, _
            ByVal NroCalicata As Long)

    Dim key As String
    Dim FotoA As String, FotoB As String, FotoC As String

    key = CStr(NroCalicata)

    '====================================
    ' LIMPIEZA SOLO VISUAL (NO SHAPES SI NO CAMBIA)
    '====================================
    EliminarImagenes ws

    '====================================
    ' CACHE DICT (ULTRA RÁPIDO)
    '====================================
    If DicFotos.Exists(key & "_A") Then FotoA = DicFotos(key & "_A")
    If DicFotos.Exists(key & "_B") Then FotoB = DicFotos(key & "_B")
    If DicPerfil.Exists(key & "_C") Then FotoC = DicPerfil(key & "_C")

    '====================================
    ' INSERT FAST MODE
    '====================================
    '=========================
    ' INSERTAR IMÁGENES
    '=========================
    If FotoA <> "" Then
        InsertarImagenEnMarco ws, FotoA, ws.Range("A48:S65"), IMG_A
    End If

    If FotoB <> "" Then
        InsertarImagenEnMarco ws, FotoB, ws.Range("T48:Y65"), IMG_B
    End If

    If FotoC <> "" Then
        InsertarImagenEnMarco ws, FotoC, ws.Range("K15:L44"), IMG_C
    End If

End Sub

Private Sub InsertarFast( _
        ByVal ws As Worksheet, _
        ByVal Ruta As String, _
        ByVal RangoTxt As String, _
        ByVal Nombre As String)

    Dim shp As Shape
    Dim r As Range

    If Len(Ruta) = 0 Then Exit Sub

    Set r = ws.Range(RangoTxt)

    '====================================
    ' ELIMINA SOLO SI EXISTE
    '====================================
    On Error Resume Next
    ws.Shapes(Nombre).Delete
    On Error GoTo 0

    '====================================
    ' INSERT (OPTIMIZADO)
    '====================================
    Set shp = ws.Shapes.AddPicture( _
        Filename:=Ruta, _
        LinkToFile:=msoFalse, _
        SaveWithDocument:=msoTrue, _
        Left:=r.Left, _
        Top:=r.Top, _
        Width:=r.Width, _
        Height:=r.Height)

    shp.Name = Nombre

    '====================================
    ' AJUSTE DIRECTO (SIN CÁLCULOS EXTRA)
    '====================================
    shp.LockAspectRatio = msoFalse
    shp.Placement = xlMoveAndSize

End Sub

Private Sub EliminarImagenes(ByVal ws As Worksheet)

    On Error Resume Next

    '====================================
    ' ELIMINAR IMÁGENES
    '====================================
    ws.Shapes(IMG_A).Delete
    ws.Shapes(IMG_B).Delete
    ws.Shapes(IMG_C).Delete

    On Error GoTo 0
 
End Sub

Public Sub LimpiarTODO(ByVal ws As Worksheet)

    On Error Resume Next

    '====================================
    ' ELIMINAR IMÁGENES
    '====================================
    ws.Shapes(IMG_A).Delete
    ws.Shapes(IMG_B).Delete
    ws.Shapes(IMG_C).Delete

    On Error GoTo 0

    '====================================
    ' LIMPIAR BLOQUE B (ESTRATOS)
    '====================================
    With ws.Range("B15:B44")
        .UnMerge
        .ClearContents
        .Interior.ColorIndex = xlNone

        'QUITAR SOLO BORDES INTERNOS
        .Borders(xlInsideHorizontal).LineStyle = xlNone
        .Borders(xlInsideVertical).LineStyle = xlNone
    End With

    '====================================
    ' LIMPIAR BLOQUE E:Y (DESCRIPCIÓN)
    '====================================
    With ws.Range("E15:E44")
        .UnMerge
        .ClearContents
        .Interior.ColorIndex = xlNone

        'QUITAR SOLO BORDES INTERNOS
        .Borders(xlInsideHorizontal).LineStyle = xlNone
        '.Borders(xlInsideVertical).LineStyle = xlNone
    End With
    
    '====================================
    ' LIMPIAR BLOQUE E:Y (DESCRIPCIÓN)
    '====================================
    With ws.Range("G15:H44")
        .UnMerge
        .ClearContents
        .Interior.ColorIndex = xlNone

        'QUITAR SOLO BORDES INTERNOS
        .Borders(xlInsideHorizontal).LineStyle = xlNone
        .Borders(xlInsideVertical).LineStyle = xlNone
    End With
    
    '====================================
    ' LIMPIAR BLOQUE E:Y (DESCRIPCIÓN)
    '====================================
    With ws.Range("I15:J44")
        .UnMerge
        .ClearContents
        .Interior.ColorIndex = xlNone

        'QUITAR SOLO BORDES INTERNOS
        .Borders(xlInsideHorizontal).LineStyle = xlNone
        .Borders(xlInsideVertical).LineStyle = xlNone
    End With
    
            '====================================
    ' LIMPIAR BLOQUE E:Y (DESCRIPCIÓN)
    '====================================
    With ws.Range("M15:Y44")
        .UnMerge
        .ClearContents
        .Interior.ColorIndex = xlNone

        'QUITAR SOLO BORDES INTERNOS
        .Borders(xlInsideHorizontal).LineStyle = xlNone
        .Borders(xlInsideVertical).LineStyle = xlNone
    End With
 
End Sub

Private Sub CrearCarpetaSiNoExiste(ByVal Ruta As String)

    Dim FSO As Object

    Set FSO = CreateObject("Scripting.FileSystemObject")

    If Not FSO.FolderExists(Ruta) Then
        FSO.CreateFolder Ruta
    End If

End Sub

Private Function CrearHojaControl() As Worksheet

    On Error Resume Next

    Application.DisplayAlerts = False
    Worksheets("CONTROL_GENERACION").Delete
    Application.DisplayAlerts = True

    On Error GoTo 0

    Set CrearHojaControl = Worksheets.Add

    CrearHojaControl.Name = "CONTROL_GENERACION"

    CrearHojaControl.Range("A1:H1").Value = Array( _
        "CALICATA", _
        "FOTO A", _
        "FOTO B", _
        "FOTO C", _
        "PDF", _
        "XLSX", _
        "ESTADO", _
        "MENSAJE", _
        "FECHA")

    With CrearHojaControl.Rows(1)
        .Font.Bold = True
    End With

    '====================================
    ' ANCHOS DE COLUMNA
    '====================================
    CrearHojaControl.Columns("A:G").ColumnWidth = 8.57

    CrearHojaControl.Columns("H:I").ColumnWidth = 23.57

    '====================================
    ' FORMATO ENCABEZADO
    '====================================
    With CrearHojaControl.Range("A1:I1")

        .HorizontalAlignment = xlCenter
        .VerticalAlignment = xlCenter
        .WrapText = True

    End With

    '====================================
    ' CONGELAR ENCABEZADO
    '====================================
    CrearHojaControl.Range("A2").Select

    ActiveWindow.FreezePanes = True

End Function

Private Sub RegistrarControl( _
            ByVal ws As Worksheet, _
            ByVal calicata As Long, _
            ByVal FotoA As Boolean, _
            ByVal FotoB As Boolean, _
            ByVal FotoC As Boolean, _
            ByVal PDF As Boolean, _
            ByVal XLSX As Boolean, _
            ByVal Estado As String, _
            ByVal Mensaje As String)

    Dim fila As Long

    fila = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row + 1

    ws.Cells(fila, 1).Value = calicata
    ws.Cells(fila, 2).Value = IIf(FotoA, "OK", "NO")
    ws.Cells(fila, 3).Value = IIf(FotoB, "OK", "NO")
    ws.Cells(fila, 4).Value = IIf(FotoC, "OK", "NO")
    ws.Cells(fila, 5).Value = IIf(PDF, "OK", "NO")
    ws.Cells(fila, 6).Value = IIf(XLSX, "OK", "NO")
    ws.Cells(fila, 7).Value = Estado
    ws.Cells(fila, 8).Value = Mensaje
    ws.Cells(fila, 9).Value = Now

End Sub

'=========================================================
' INSERTAR IMAGEN EN MARCO
'=========================================================
Private Sub InsertarImagenEnMarco( _
            ByVal ws As Worksheet, _
            ByVal RutaImagen As String, _
            ByVal Marco As Range, _
            ByVal NombreImagen As String)

    Dim shp As Shape

    Dim AnchoMarco As Double
    Dim AltoMarco As Double
    
    Dim TipoImg As String
       

    Const OFFSET As Double = 1   ' ajusta aquí si quieres más abajo

    If Len(Dir(RutaImagen)) = 0 Then Exit Sub

    '====================================
    ' ELIMINAR IMAGEN PREVIA
    '====================================
    On Error Resume Next
    ws.Shapes(NombreImagen).Delete
    On Error GoTo 0

    '====================================
    ' INSERTAR IMAGEN
    '====================================
    Set shp = ws.Shapes.AddPicture( _
                    Filename:=RutaImagen, _
                    LinkToFile:=msoFalse, _
                    SaveWithDocument:=msoTrue, _
                    Left:=0, _
                    Top:=0, _
                    Width:=-1, _
                    Height:=-1)
    
    shp.Name = NombreImagen
    
    '====================================
    ' EXTRAER TIPO DESDE "IMG_A", "IMG_B", etc
    '====================================
    TipoImg = Right(NombreImagen, 1)

    '====================================
    ' APLICAR RESIZE SEGÚN TIPO
    '====================================
    Call ResizeImagenPorTipo(shp, TipoImg)
    
    '====================================
    ' DIMENSIONES DEL MARCO
    '====================================
    AnchoMarco = Marco.Width
    AltoMarco = Marco.Height

    '====================================
    ' FORZAR DIMENSIONES (SIN PROPORCIÓN)
    '====================================
    shp.LockAspectRatio = msoFalse

    ' Ancho reducido
    shp.Width = AnchoMarco * 0.95

    ' Alto casi completo (evita recorte visual)
    shp.Height = AltoMarco * 0.99

    '====================================
    ' CENTRADO PERFECTO + AJUSTE VERTICAL
    '====================================
    shp.Left = Marco.Left + ((AnchoMarco - shp.Width) / 2) + 0.5 * OFFSET

    shp.Top = Marco.Top + (AltoMarco - shp.Height) / 2 + 1.05 * OFFSET

    '====================================
    ' COMPORTAMIENTO EXCEL
    '====================================
    shp.Placement = xlMoveAndSize

    'Application.ScreenUpdating = False
    
End Sub

Private Sub InsertarImagenEnMarcoAAAA( _
            ByVal ws As Worksheet, _
            ByVal RutaImagen As String, _
            ByVal Marco As Range, _
            ByVal NombreImagen As String)

    Dim shp As Shape

    Dim AnchoMarco As Double
    Dim AltoMarco As Double

    Const OFFSET As Double = 1

    If Len(Dir(RutaImagen)) = 0 Then Exit Sub

    '------------------------------------
    ' ELIMINAR IMAGEN PREVIA
    '------------------------------------
    On Error Resume Next
    ws.Shapes(NombreImagen).Delete
    On Error GoTo 0

    '------------------------------------
    ' INSERTAR IMAGEN
    '------------------------------------
    Set shp = ws.Shapes.AddPicture( _
                    Filename:=RutaImagen, _
                    LinkToFile:=msoFalse, _
                    SaveWithDocument:=msoTrue, _
                    Left:=0, _
                    Top:=0, _
                    Width:=-1, _
                    Height:=-1)

    shp.Name = NombreImagen

    '------------------------------------
    ' DIMENSIONES DEL MARCO
    '------------------------------------
    AnchoMarco = Marco.Width
    AltoMarco = Marco.Height

    '------------------------------------
    ' FORZAR DIMENSIONES
    '------------------------------------
    shp.LockAspectRatio = msoFalse

    shp.Width = AnchoMarco * 0.9
    shp.Height = AltoMarco

    '------------------------------------
    ' CENTRADO + OFFSET FINO
    '------------------------------------
    shp.Left = Marco.Left + ((AnchoMarco - shp.Width) / 2) + OFFSET
    shp.Top = Marco.Top + ((AltoMarco - shp.Height) / 2) - 5 * OFFSET

    '------------------------------------
    ' COMPORTAMIENTO EXCEL
    '------------------------------------
    shp.Placement = xlMoveAndSize

End Sub

Public Sub DibujarEstratos(ByVal NroCalicata As String)

    Dim wsRes As Worksheet
    Dim wsReg As Worksheet
    Dim wsRegDB As Worksheet
    
    Dim UltFila As Long
    Dim i As Long, startRow As Long, j As Long

    Dim calicata As String
    Dim Estrato As String
    Dim rangoProf As String
    Dim partes() As String

    Dim topProf As Double
    Dim bottomProf As Double
    Dim espesor As Double
    Dim maxProf As Double

    Dim filaTop As Long
    Dim filaBottom As Long

    Dim rngB As Range
    Dim rngC As Range

    Dim matchFound As Boolean

    Const escala As Double = 20

    Set wsRes = Worksheets("Resumen")
    Set wsReg = Worksheets("Registro")
    Set wsRegDB = Worksheets("BD_PR_PE")

    
    '===============================
    ' LIMPIEZA
    '===============================
    With wsReg.Range("B15:B44")
        .UnMerge
        .ClearContents
        .Interior.Pattern = xlNone
    End With

    UltFila = wsRes.Cells(wsRes.Rows.Count, "C").End(xlUp).Row

    '===============================
    ' BUSCAR INICIO
    '===============================
    For i = 10 To UltFila
        If Trim(wsRes.Cells(i, "C").Value) = Trim(NroCalicata) Then
            startRow = i
            matchFound = True
            Exit For
        End If
    Next i

    If Not matchFound Then
        MsgBox "No se encontró la calicata: " & NroCalicata, vbExclamation
        Exit Sub
    End If

    '===============================
    ' CALCULAR PROFUNDIDAD MÁXIMA
    '===============================
    maxProf = 0

    For j = startRow To UltFila

        If Trim(wsRes.Cells(j, "C").Value) <> Trim(NroCalicata) Then Exit For

        rangoProf = wsRes.Cells(j, "F").Text

        If InStr(rangoProf, "-") > 0 Then
            partes = Split(rangoProf, "-")

            If IsNumeric(Replace(partes(1), ",", ".")) Then
                If CDbl(Replace(partes(1), ",", ".")) > maxProf Then
                    maxProf = CDbl(Replace(partes(1), ",", "."))
                End If
            End If
        End If

    Next j

    '===============================
    ' ITERAR BLOQUE
    '===============================
    i = startRow

    Do While i <= UltFila

        calicata = Trim(CStr(wsRes.Cells(i, "C").Value))
        If calicata <> Trim(NroCalicata) Then Exit Do

        Estrato = wsRes.Cells(i, "E").Value

        rangoProf = NormalizarProfundidad(wsRes.Cells(i, "F").Text)

        If InStr(rangoProf, "-") = 0 Then
            i = i + 1
            GoTo siguiente
        End If

        partes = Split(rangoProf, "-")

        topProf = CDbl(Replace(partes(0), ",", "."))
        bottomProf = CDbl(Replace(partes(1), ",", "."))

        espesor = bottomProf - topProf

        filaTop = 15 + (topProf * escala)
        filaBottom = 15 + (bottomProf * escala)

        Debug.Print "Estrato:", Estrato, _
                    "Top:", topProf, _
                    "Bottom:", bottomProf, _
                    "Espesor:", espesor

        '===============================
        ' COLUMNA B (ESTRUCTURA GEOTÉCNICA)
        '===============================
        Set rngB = wsReg.Range(wsReg.Cells(filaTop, "B"), wsReg.Cells(filaBottom - 1, "B"))

        With rngB

            .UnMerge
            .Merge

            .Value = espesor
            .NumberFormat = "0.00"

            .HorizontalAlignment = xlCenter
            .VerticalAlignment = xlCenter

            .Font.Name = "Arial Narrow"
            .Font.Size = 9

            .Borders.LineStyle = xlContinuous
            .Borders(xlInsideVertical).LineStyle = xlContinuous

            With .Borders(xlEdgeBottom)
                If bottomProf < maxProf Then
                    .LineStyle = xlContinuous
                    .Weight = xlThin
                Else
                    .LineStyle = xlContinuous
                    .Weight = xlMedium
                End If
            End With

        End With

        '===============================
        ' COLUMNA E (ETIQUETA ESTRATO)
        '===============================
        Set rngC = wsReg.Range(wsReg.Cells(filaTop, "E"), wsReg.Cells(filaBottom - 1, "E"))

        With rngC

            .UnMerge
            .Merge

            .Value = wsRes.Cells(i, "E").Value

            .HorizontalAlignment = xlCenter
            .VerticalAlignment = xlCenter

            .Font.Name = "Arial Narrow"
            .Font.Size = 9
            
            .Borders.LineStyle = xlContinuous
            .Borders(xlInsideVertical).LineStyle = xlContinuous

            With .Borders(xlEdgeBottom)
                If bottomProf < maxProf Then
                    .LineStyle = xlContinuous
                    .Weight = xlThin
                Else
                    .LineStyle = xlContinuous
                    .Weight = xlMedium
                End If
            End With

        End With
        
        '===============================
        ' COLUMNA W (SUCS)
        '===============================
        Set rngC = wsReg.Range(wsReg.Cells(filaTop, "G"), wsReg.Cells(filaBottom - 1, "H"))

        With rngC

            .UnMerge
            .Merge

            .Value = wsRes.Cells(i, "W").Value

            .HorizontalAlignment = xlCenter
            .VerticalAlignment = xlCenter

            .Font.Name = "Arial Narrow"
            .Font.Size = 9
            
            .Borders.LineStyle = xlContinuous
            .Borders(xlInsideVertical).LineStyle = xlContinuous

            With .Borders(xlEdgeBottom)
                If bottomProf < maxProf Then
                    .LineStyle = xlContinuous
                    .Weight = xlThin
                Else
                    .LineStyle = xlContinuous
                    .Weight = xlMedium
                End If
            End With

        End With
        
        '===============================
        ' COLUMNA X (AASTHO)
        '===============================
        Set rngC = wsReg.Range(wsReg.Cells(filaTop, "I"), wsReg.Cells(filaBottom - 1, "J"))

        With rngC

            .UnMerge
            .Merge

            .Value = wsRes.Cells(i, "X").Value
            
            .HorizontalAlignment = xlCenter
            .VerticalAlignment = xlCenter

            .Font.Name = "Arial Narrow"
            .Font.Size = 9
            
            .Borders.LineStyle = xlContinuous
            .Borders(xlInsideVertical).LineStyle = xlContinuous

            With .Borders(xlEdgeBottom)
                If bottomProf < maxProf Then
                    .LineStyle = xlContinuous
                    .Weight = xlThin
                Else
                    .LineStyle = xlContinuous
                    .Weight = xlMedium
                End If
            End With

        End With
        
        '===============================
        ' COLUMNA DESCRIPCION
        '===============================
        Set rngC = wsReg.Range(wsReg.Cells(filaTop, "M"), wsReg.Cells(filaBottom - 1, "Y"))
        Dim tipoSuelo As String
        Dim Arena, Grava As Double '= 100 - % que pasa N°4
        tipoSuelo = wsRes.Cells(i, "W").Value
        
        With rngC

            .UnMerge
            .Merge

            '.Value = GetDescripcionSUCS(wsRes.Cells(i, "W").Value) & " " & _
                    Format(wsRes.Cells(i, "AH").Value, "0.00") & " " & _
                    "% de Grava con tamaño Max = " & Format(wsRes.Cells(i, "G").Value, "0.00") & _
                    " de forma Subangular " & Format(wsRes.Cells(i, "AI").Value, "0.00") & _
                    "% de Arena y pasante de la Malla Nº200 = " & Format(wsRes.Cells(i, "S").Value, "0.00") & _
                    "% Material no Plastico, Contenido de Humedad = " & _
                    Format(wsRes.Cells(i, "Y").Value, "0.00") & "%, " & _
                    GetEstratoBD(NroCalicata, Estrato)
                    
             '.Value = ConstruirDescripcionEstrato( _
                    wsRes.Cells(i, "W").Value, _
                    wsRes.Cells(i, "AH").Value, _
                    wsRes.Cells(i, "G").Value, _
                    wsRes.Cells(i, "AI").Value, _
                    wsRes.Cells(i, "S").Value, _
                    wsRes.Cells(i, "Y").Value, _
                    NroCalicata, _
                    Estrato)
                    
                Grava = 100 - wsRes.Cells(i, "M").Value
                Arena = wsRes.Cells(i, "M").Value - wsRes.Cells(i, "S").Value
                
                '===============================
                ' LÓGICA ROCA / SUELO
                '===============================
                If EsRoca(tipoSuelo, i, "W") Then
                
                    .Value = tipoSuelo & ", " & _
                             GetEstratoBD(NroCalicata, Estrato)
                
                Else
                
                    .Value = GetDescripcionSUCS(tipoSuelo) & " " & _
                            Format(Grava, "0.00") & "% de Grava " & _
                            " de forma Subangular, " & _
                            Format(Arena, "0.00") & "% de Arena y pasante de la Malla Nº200 = " & _
                            Format(wsRes.Cells(i, "S").Value, "0.00") & _
                            "% Material no Plastico, LL=" & Format(wsRes.Cells(i, "T").Value, "0.00") & _
                            "%, IP=" & Format(wsRes.Cells(i, "V").Value, "0.00") & "% y con Contenido de Humedad = " & _
                            Format(wsRes.Cells(i, "Y").Value, "0.00") & "%, " & _
                            GetEstratoBD(NroCalicata, Estrato)
                
                End If

            .HorizontalAlignment = xlCenter
            .VerticalAlignment = xlCenter

            .Font.Name = "Arial Narrow"
            .Font.Size = 9
            
            .Borders.LineStyle = xlContinuous
            .Borders(xlInsideVertical).LineStyle = xlContinuous

            With .Borders(xlEdgeBottom)
                If bottomProf < maxProf Then
                    .LineStyle = xlContinuous
                    .Weight = xlThin
                Else
                    .LineStyle = xlContinuous
                    .Weight = xlMedium
                End If
            End With

        End With
        

siguiente:
        i = i + 1
    Loop

End Sub

'=================================================
' NORMALIZADOR DE PROFUNDIDAD (CLAVE)
'=================================================
Private Function NormalizarProfundidad(ByVal valor As String) As String

    valor = Trim(valor)

    ' Ya viene en formato correcto
    If InStr(1, valor, "-") > 0 Then
        NormalizarProfundidad = valor
        Exit Function
    End If

    ' Caso tipo 50150 ? 0,50-0,50 (heurística)
    If Len(valor) >= 4 Then

        Dim mitad As Long
        Dim a As String, b As String

        mitad = Len(valor) \ 2

        a = Left(valor, mitad)
        b = Right(valor, Len(valor) - mitad)

        NormalizarProfundidad = "0," & a & "-0," & b
        Exit Function

    End If

    NormalizarProfundidad = valor

End Function

Private Function ObtenerProfundidadNormalizada(ByVal texto As String) As Double

    Dim partes() As String
    Dim val As String

    '===============================
    ' LIMPIEZA GENERAL
    '===============================
    texto = LCase(Trim(texto))
    texto = Replace(texto, "m", "")
    texto = Replace(texto, " ", "")
    texto = Replace(texto, ",", ".")

    '===============================
    ' CASO RANGO 0.00-1.20
    '===============================
    If InStr(texto, "-") > 0 Then
        partes = Split(texto, "-")

        ' usamos el límite inferior del estrato (más correcto geotécnicamente)
        val = partes(1)
    Else
        val = texto
    End If

    '===============================
    ' CONVERSIÓN SEGURA
    '===============================
    If IsNumeric(val) Then
        ObtenerProfundidadNormalizada = CDbl(val)
    Else
        ObtenerProfundidadNormalizada = 0
    End If

End Function

Private Function ProfFila(ByVal prof As Double) As Long
    Const escala As Double = 20
    ProfundidadAPosicion = 15 + (prof * escala)
End Function

Private Function GetMaxProfundidad(ByVal calicata As String, ws As Worksheet) As Double

    Dim i As Long, ult As Long
    Dim rango As String
    Dim partes() As String
    Dim maxVal As Double

    ult = ws.Cells(ws.Rows.Count, "C").End(xlUp).Row
    maxVal = 0

    For i = 10 To ult

        If Trim(ws.Cells(i, "C").Value) = Trim(calicata) Then

            rango = ws.Cells(i, "F").Text

            If InStr(rango, "-") > 0 Then
                partes = Split(rango, "-")
                If IsNumeric(Replace(partes(1), ",", ".")) Then
                    If CDbl(Replace(partes(1), ",", ".")) > maxVal Then
                        maxVal = CDbl(Replace(partes(1), ",", "."))
                    End If
                End If
            End If

        End If

    Next i

    GetMaxProfundidad = maxVal

End Function

Public Function GetDescripcionSUCS(ByVal codigo As String) As String

    Dim partes() As String
    Dim desc1 As String, desc2 As String

    codigo = UCase(Trim(codigo))

    '===============================
    ' CASO SIMPLE (SIN HÍFEN)
    '===============================
    If InStr(codigo, "-") = 0 Then
        GetDescripcionSUCS = GetSingleSUCS(codigo)
        Exit Function
    End If

    '===============================
    ' CASO MIXTO (CON HÍFEN)
    '===============================
    partes = Split(codigo, "-")

    desc1 = GetSingleSUCS(partes(0))
    desc2 = GetSingleSUCS(partes(1))

    GetDescripcionSUCS = desc1 & " - Transicion a - " & desc2

End Function

Private Function GetSingleSUCS(ByVal codigo As String) As String

    Select Case UCase(Trim(codigo))

        Case "GW"
            GetSingleSUCS = "Grava bien gradada con excelente drenaje y alta resistencia."

        Case "GP"
            GetSingleSUCS = "Grava mal gradada, uniforme y muy permeable."

        Case "GM"
            GetSingleSUCS = "Grava limosa con reducción de permeabilidad."

        Case "GC"
            GetSingleSUCS = "Grava arcillosa con cohesión moderada."

        Case "SW"
            GetSingleSUCS = "Arena bien gradada con alta estabilidad."

        Case "SP"
            GetSingleSUCS = "Arena mal gradada con posible licuación."

        Case "SM"
            GetSingleSUCS = "Arena limosa con comportamiento intermedio."

        Case "SC"
            GetSingleSUCS = "Arena arcillosa con baja permeabilidad."

        Case "ML"
            GetSingleSUCS = "Limo de baja plasticidad."

        Case "MH"
            GetSingleSUCS = "Limo de alta plasticidad."

        Case "CL"
            GetSingleSUCS = "Arcilla de baja plasticidad."

        Case "CH"
            GetSingleSUCS = "Arcilla de alta plasticidad."

        Case "OL"
            GetSingleSUCS = "Suelo orgánico de baja plasticidad."

        Case "OH"
            GetSingleSUCS = "Suelo orgánico de alta plasticidad."

        Case "PT"
            GetSingleSUCS = "Turba altamente orgánica."

        Case Else
            GetSingleSUCS = "SUCS no reconocido (" & codigo & ")"

    End Select

End Function

Public Function GetEstratoBD(ByVal NroCalicata As String, ByVal idx As Long) As String

    Dim ws As Worksheet
    Dim UltFila As Long
    Dim i As Long
    Dim colEstratos As Variant

    Set ws = Worksheets("BD_PR_PE")

    colEstratos = Array("O", "R", "U", "X", "AA")

    '===============================
    ' AHORA: idx de 1 a 5
    '===============================
    If idx < 1 Or idx > 5 Then
        GetEstratoBD = ""
        Exit Function
    End If

    UltFila = ws.Cells(ws.Rows.Count, "G").End(xlUp).Row

    For i = 2 To UltFila

        If Trim(ws.Cells(i, "G").Value) = Trim(NroCalicata) Then
            GetEstratoBD = ws.Cells(i, colEstratos(idx - 1)).Value
            Exit Function
        End If

    Next i

    GetEstratoBD = ""

End Function

Public Function EsRoca(ByVal valor As String, Optional ByVal fila As Long = 0, Optional ByVal columna As String = "") As Boolean

    Dim Txt As String

    Txt = UCase(valor)

    ' limpiar caracteres invisibles típicos de Excel
    Txt = Replace(Txt, Chr(160), " ")
    Txt = Replace(Txt, vbCr, "")
    Txt = Replace(Txt, vbLf, "")
    Txt = Application.WorksheetFunction.Trim(Txt)

    '===========================
    ' DEBUG CON UBICACIÓN
    '===========================
    Debug.Print "-----------------------"
    Debug.Print "CELDA: [" & columna & fila & "]"
    Debug.Print "INPUT ORIGINAL : [" & valor & "]"
    Debug.Print "INPUT NORMALIZ : [" & Txt & "]"
    Debug.Print "MATCH CHECK    : ", (Txt = "ROCA SANA" Or Txt = "ROCA" Or Txt = "FRAC")

    If Txt = "ROCA SANA" Or _
       Txt = "ROCA" Or _
       Txt = "FRAC" Or _
       Txt = "ENROCADO" Or _
       Txt = "ROCA FRACTURADA" Then

        EsRoca = True
        Debug.Print "ES ROCA = TRUE"
    Else
        EsRoca = False
        Debug.Print "ES ROCA = FALSE"
    End If

End Function

Public Function ConstruirDescripcionEstrato( _
    ByVal tipoSuelo As String, _
    ByVal ah As Double, _
    ByVal Grava As Double, _
    ByVal ai As Double, _
    ByVal Arena As Double, _
    ByVal hum As Double, _
    ByVal NroCalicata As String, _
    ByVal Estrato As Long) As String

    If EsRoca(tipoSuelo) Then

        ConstruirDescripcionEstrato = tipoSuelo & ", " & _
                                      GetEstratoBD(NroCalicata, Estrato)

    Else

        ConstruirDescripcionEstrato = GetDescripcionSUCS(tipoSuelo) & " " & _
                                      Format(ah, "0.00") & " " & _
                                      "% de Grava con tamaño Max = " & Format(Grava, "0.00") & _
                                      " de forma Subangular " & Format(ai, "0.00") & _
                                      "% de Arena y pasante de la Malla Nº200 = " & Format(Arena, "0.00") & _
                                      "% Material no Plastico, Contenido de Humedad = " & _
                                      Format(hum, "0.00") & "%, " & _
                                      GetEstratoBD(NroCalicata, Estrato)

    End If

End Function

Private Sub ResizeImagenPorTipo( _
            ByVal shp As Shape, _
            ByVal Tipo As String)

    Dim w As Double, h As Double

    Select Case UCase(Tipo)

        Case "A"
            w = 750: h = 355

        Case "B"
            w = 220: h = 355

        Case "C"
            w = 125: h = 600

        Case Else
            Exit Sub

    End Select

    shp.LockAspectRatio = msoFalse
    shp.Width = w
    shp.Height = h

End Sub


Public Sub ImprimirCalicataUnica(ByVal calicata As String, ByVal cod As String)

    Dim ws As Worksheet
    Dim RutaBase As String
    Dim rutaFotos As String
    Dim RutaCalicatas As String
    Dim wsControl As Worksheet

    Static DicInicializado As Boolean

    Set ws = Worksheets("Registro")

    RutaBase = ThisWorkbook.Path
    rutaFotos = RutaBase & "\CALICATA-FOTOS"
    RutaCalicatas = RutaBase & "\CALICATA-PERFIL"

    '====================================
    ' INDEXAR SOLO UNA VEZ
    '====================================
    If Not DicInicializado Then

        Set DicFotos = IndexarFotos(rutaFotos)
        Set DicPerfil = IndexarFotos(RutaCalicatas, "C")

        Set wsControl = CrearHojaControl

        DicInicializado = True

    Else

        'Set wsControl = Worksheets("CONTROL_GENERACION")

    End If

    '====================================
    ' LIMPIEZA
    '====================================
    Call LimpiarTODO(ws)

    '====================================
    ' CARGAR CÓDIGO (BD)
    '====================================
    ws.Range("F2").Value = cod

    Application.Calculate

    '====================================
    ' DIBUJAR ESTRATOS
    '====================================
    Call DibujarEstratos(calicata)

    '====================================
    ' IMÁGENES
    '====================================
    Call ImpreseionCalicata(ws, calicata)
    
    Worksheets("Registro").Activate

End Sub

