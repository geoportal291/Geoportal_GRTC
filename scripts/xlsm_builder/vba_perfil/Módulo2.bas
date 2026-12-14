Attribute VB_Name = "Módulo2"
Option Explicit

Public Type tPatron

    NombreReal As String
    escala As Double
    Angulo As Double

End Type

Public acadApp As Object
Public acadDoc As Object

' =========================================================
' CONEXION AUTOCAD
' =========================================================
Private Sub ConectarAutoCAD()

    On Error Resume Next
    
    Set acadApp = GetObject(, "AutoCAD.Application")
    
    If acadApp Is Nothing Then
    
        Set acadApp = CreateObject("AutoCAD.Application")
        acadApp.Visible = True
        
    End If
    
    Set acadDoc = acadApp.ActiveDocument
    
    If acadDoc Is Nothing Then
        Set acadDoc = acadApp.Documents.Add
    End If

End Sub

' =========================================================
' BOTON
' =========================================================
Public Sub btnDibujar_Click()

    ' =====================================================
    ' OPTIMIZACION EXCEL
    ' =====================================================
    
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Application.Calculation = xlCalculationManual

    On Error GoTo Salir

    ' =====================================================
    ' CONECTAR AUTOCAD
    ' =====================================================

    Call ConectarAutoCAD
    
    If EsCanceladoAutoCAD Then GoTo Salir

    Dim pt As Variant
    
    Dim fila As Long
    Dim NumeroInicial As Long

    ' =====================================================
    ' OBTENER FILA
    ' =====================================================
    
    fila = ObtenerFilaCalicata(NumeroInicial)

    If EsCanceladoAutoCAD Then GoTo Salir
    
    If fila = -1 Then GoTo Salir

    ' =====================================================
    ' PUNTO
    ' =====================================================
    
    pt = acadDoc.Utility.GetPoint(, _
            vbCrLf & "Seleccione punto de inserción: ")

    If EsCanceladoAutoCAD Then GoTo Salir

    ' =====================================================
    ' DIBUJAR BASE
    ' =====================================================
    
    Call CrearBaseSenal( _
            CDbl(pt(0)), _
            CDbl(pt(1)))

    DoEvents

    If EsCanceladoAutoCAD Then GoTo Salir

    ' =====================================================
    ' CREAR TEXTOS
    ' =====================================================
    
    Call CrearTextosEstratos( _
            CDbl(pt(0)), _
            CDbl(pt(1)), _
            fila, _
            NumeroInicial)

    DoEvents

    If EsCanceladoAutoCAD Then GoTo Salir

    ' =====================================================
    ' CREAR PRINT
    ' =====================================================
    
    Call CrearPRINT( _
            CDbl(pt(0)), _
            CDbl(pt(1)), _
            NumeroInicial)

    DoEvents

    If EsCanceladoAutoCAD Then GoTo Salir

    ' =====================================================
    ' REGEN FINAL
    ' =====================================================
    
    'acadDoc.Regen acAllViewports

Salir:

    ' =====================================================
    ' RESTAURAR EXCEL
    ' =====================================================
    
    Application.ScreenUpdating = True
    Application.EnableEvents = True
    Application.Calculation = xlCalculationAutomatic

    Err.Clear

End Sub



' =========================================================
' DIBUJAR LINEA OPTIMIZADA
' =========================================================
Public Sub DibujarLinea( _
            ByVal x1 As Double, _
            ByVal y1 As Double, _
            ByVal x2 As Double, _
            ByVal y2 As Double, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal TipoLinea As String = "Continuous", _
            Optional ByVal Grosor As Double = 0#, _
            Optional ByVal EscalaTipoLinea As Double = 1#)

    Static TiposCargados As Object
    
    If TiposCargados Is Nothing Then
        Set TiposCargados = CreateObject("Scripting.Dictionary")
    End If

    Dim P1(0 To 2) As Double
    Dim P2(0 To 2) As Double
    
    Dim objLinea As Object

    P1(0) = x1
    P1(1) = y1
    
    P2(0) = x2
    P2(1) = y2

    Set objLinea = acadDoc.ModelSpace.AddLine(P1, P2)

    ' CAPA
    
    If NombreCapa <> "" Then
        objLinea.Layer = NombreCapa
    End If

    ' LINETYPE
    
    If Not TiposCargados.Exists(UCase(TipoLinea)) Then
    
        On Error Resume Next
        acadDoc.Linetypes.Load TipoLinea, "acad.lin"
        On Error GoTo 0
        
        TiposCargados.Add UCase(TipoLinea), True
        
    End If

    objLinea.LineType = TipoLinea
    objLinea.LinetypeScale = EscalaTipoLinea

    ' GROSOR
    
    If Grosor > 0 Then
        objLinea.LineWeight = ConvertirGrosorLineweight(Grosor)
    End If

End Sub

' =========================================================
' CREAR POLILINEA
' =========================================================
Public Function CrearPolilineaCerrada(coords As Variant) As Object

    Dim pline As Object
    
    Set pline = acadDoc.ModelSpace.AddLightWeightPolyline(coords)
    
    pline.Closed = True
    
    Set CrearPolilineaCerrada = pline

End Function

' =========================================================
' HATCH OPTIMIZADO + SEGURO (CON FALLBACK)
' =========================================================
Public Function HacerHatch( _
                    Entidad As Object, _
                    Patron As String, _
                    escala As Double, _
                    Optional NombreCapa As String = "") As Object

    Dim hatchObj As Object
    Dim outerLoop(0 To 0) As Object
    Dim patronSeguro As String

    On Error GoTo Fallback

    ' =========================================
    ' VALIDAR PATRÓN ANTES DE USARLO
    ' =========================================
    patronSeguro = PatronValido(Patron)

    ' CREAR HATCH
    Set hatchObj = acadDoc.ModelSpace.AddHatch(0, patronSeguro, True)

    ' LOOP
    Set outerLoop(0) = Entidad
    hatchObj.AppendOuterLoop outerLoop

    ' PROPIEDADES
    hatchObj.PatternScale = escala

    ' CAPA
    If Trim(NombreCapa) <> "" Then
        hatchObj.Layer = NombreCapa
    End If

    hatchObj.Evaluate

    Set HacerHatch = hatchObj
    Exit Function

' =========================================================
' FALLBACK TOTAL SI ALGO FALLA
' =========================================================
Fallback:

    Err.Clear

    On Error Resume Next

    Set hatchObj = acadDoc.ModelSpace.AddHatch(0, "SOLID", True)

    Set outerLoop(0) = Entidad
    hatchObj.AppendOuterLoop outerLoop

    hatchObj.PatternScale = 1#
    hatchObj.Evaluate

    If Trim(NombreCapa) <> "" Then
        hatchObj.Layer = NombreCapa
    End If

    Set HacerHatch = hatchObj

End Function

' =========================================================
' CREAR BASE
' =========================================================
Public Sub CrearBaseSenal(ByVal px As Double, ByVal py As Double)

    Dim i As Integer
    
    Dim xIzq As Double
    Dim xDer As Double
    
    Dim ySup As Double
    Dim yInf As Double
    
    Dim xxIzq As Double
    Dim xxDer As Double
    
    Dim yySup As Double
    Dim yyInf As Double

    ' =====================================================
    ' CAPAS
    ' =====================================================
    
    If Not ExisteCapa("BORDE") Then acadDoc.Layers.Add "BORDE"
    If Not ExisteCapa("TEXTOS") Then acadDoc.Layers.Add "TEXTOS"

    ' =====================================================
    ' BASE
    ' =====================================================
    
    xIzq = px
    xDer = px + 664
    
    ySup = py
    yInf = py - 220

    ' VERTICALES
    
    DibujarLinea xIzq, ySup, xIzq, yInf
    
    DibujarLinea xIzq + 40, ySup, xIzq + 40, yInf
    
    DibujarLinea xIzq + 64, ySup, xIzq + 64, yInf
    
    DibujarLinea xDer, ySup, xDer, yInf

    ' HORIZONTALES
    
    DibujarLinea xIzq, ySup, xDer, ySup
    
    DibujarLinea xIzq, yInf, xDer, yInf

    ' =====================================================
    ' AREA INTERNA
    ' =====================================================
    
    xxIzq = px + 64
    xxDer = px + 664
    
    yySup = py - 5
    yyInf = py - 212

    DibujarLinea xxIzq, yySup, xxDer, yySup
    
    DibujarLinea xxIzq, yyInf, xxDer, yyInf

    ' =====================================================
    ' VERTICALES INTERNAS
    ' =====================================================
    
    For i = 1 To 19
    
        DibujarLinea _
            xxIzq + i * 30, _
            yySup, _
            xxIzq + i * 30, _
            yySup - 207
            
    Next i

    ' =====================================================
    ' REGLA
    ' =====================================================
    
    For i = 1 To 2
    
        DibujarLinea _
            xxIzq - i * 3, _
            yySup, _
            xxIzq - i * 3, _
            yySup - 200
            
    Next i

    ' =====================================================
    ' HORIZONTALES ITERADAS
    ' =====================================================
    
    For i = 0 To 20

        ' CONTINUA
        
        DibujarLinea _
            xxIzq, _
            yySup - i * 10, _
            xxIzq - 6, _
            yySup - i * 10, _
            "BORDE", _
            "Continuous", _
            0.3

        ' DASHED2
        
        DibujarLinea _
            xxIzq - 6, _
            yySup - i * 10, _
            xxIzq - 15, _
            yySup - i * 10, _
            "BORDE", _
            "DASHED2", _
            0.3, _
            5

    Next i

    ' =====================================================
    ' TEXTOS x-x
    ' =====================================================
        CrearMTexto _
                    "Profundidad (m)", _
                    xxIzq - 35, _
                    py - 75, _
                    4, _
                    "TEXTOS", _
                    "Standard", _
                    90, _
                    "MC"
    
    For i = 0 To 20
    
       CrearTexto _
    FormPro(i), _
    xxIzq - 21.5, _
    yySup - i * 10, _
    3, _
    "TEXTOS", _
    "Standard", _
    0, _
    "BL"
            
            
    Next i

    ' =====================================================
    ' HATCH
    ' =====================================================
    
    CrHatch xxIzq, yySup

    ' =====================================================
    ' REGENERAR SOLO UNA VEZ
    ' =====================================================
    
    'acadDoc.Regen acAllViewports

End Sub

' =========================================================
' EXISTE CAPA
' =========================================================
Public Function ExisteCapa(ByVal NombreCapa As String) As Boolean

    Dim Capa As Object
    
    ExisteCapa = False
    
    For Each Capa In acadDoc.Layers
    
        If UCase(Capa.Name) = UCase(NombreCapa) Then
        
            ExisteCapa = True
            Exit Function
            
        End If
        
    Next Capa

End Function

' =========================================================
' GROSOR
' =========================================================
Public Function ConvertirGrosorLineweight(ByVal mm As Double) As Integer

    ConvertirGrosorLineweight = mm * 100

End Function

' =========================================================
' TEXTO
' =========================================================
Public Sub CrearTexto( _
            ByVal texto As String, _
            ByVal x As Double, _
            ByVal y As Double, _
            Optional ByVal Altura As Double = 2.5, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal NombreEstilo As String = "STANDARD", _
            Optional ByVal Rotacion As Double = 0#, _
            Optional ByVal Justify As String = "BC")

    Dim pto(0 To 2) As Double
    
    Dim objTexto As Object
    
    Dim TipoAlineacion As Integer

    ' =========================================
    ' PUNTO
    ' =========================================
    
    pto(0) = x
    pto(1) = y
    pto(2) = 0

    ' =========================================
    ' CREAR TEXTO
    ' =========================================
    
    Set objTexto = acadDoc.ModelSpace.AddText( _
                        texto, _
                        pto, _
                        Altura)

    ' =========================================
    ' CAPA
    ' =========================================
    
    If Trim(NombreCapa) <> "" Then
        objTexto.Layer = NombreCapa
    End If

    ' =========================================
    ' ESTILO
    ' =========================================
    
    objTexto.StyleName = NombreEstilo

    ' =========================================
    ' ROTACION
    ' =========================================
    
    objTexto.Rotation = Rotacion * 3.14159265358979 / 180#

    ' =========================================
    ' JUSTIFICACION
    ' =========================================
    
    Select Case UCase(Trim(Justify))

    ' =====================================
    ' LEFT
    ' =====================================
    
    Case "L"
        TipoAlineacion = 0

    ' =====================================
    ' CENTER
    ' =====================================
    
    Case "C"
        TipoAlineacion = 1

    ' =====================================
    ' RIGHT
    ' =====================================
    
    Case "R"
        TipoAlineacion = 2

    ' =====================================
    ' ALIGNED
    ' =====================================
    
    Case "A"
        TipoAlineacion = 3

    ' =====================================
    ' MIDDLE
    ' =====================================
    
    Case "M"
        TipoAlineacion = 4

    ' =====================================
    ' FIT
    ' =====================================
    
    Case "F"
        TipoAlineacion = 5

    ' =====================================
    ' TOP LEFT
    ' =====================================
    
    Case "TL"
        TipoAlineacion = 6

    ' =====================================
    ' TOP CENTER
    ' =====================================
    
    Case "TC"
        TipoAlineacion = 7

    ' =====================================
    ' TOP RIGHT
    ' =====================================
    
    Case "TR"
        TipoAlineacion = 8

    ' =====================================
    ' MIDDLE LEFT
    ' =====================================
    
    Case "ML"
        TipoAlineacion = 9

    ' =====================================
    ' MIDDLE CENTER
    ' =====================================
    
    Case "MC"
        TipoAlineacion = 10

    ' =====================================
    ' MIDDLE RIGHT
    ' =====================================
    
    Case "MR"
        TipoAlineacion = 11

    ' =====================================
    ' BOTTOM LEFT
    ' =====================================
    
    Case "BL"
        TipoAlineacion = 12

    ' =====================================
    ' BOTTOM CENTER
    ' =====================================
    
    Case "BC"
        TipoAlineacion = 13

    ' =====================================
    ' BOTTOM RIGHT
    ' =====================================
    
    Case "BR"
        TipoAlineacion = 14

    ' =====================================
    ' DEFAULT
    ' =====================================
    
    Case Else
        TipoAlineacion = 0

End Select

    objTexto.Alignment = TipoAlineacion
    
    objTexto.TextAlignmentPoint = pto

    'objTexto.Update

End Sub

Public Sub CrearMText( _
            ByVal texto As String, _
            ByVal x As Double, _
            ByVal y As Double, _
            Optional ByVal Altura As Double = 2.5, _
            Optional ByVal ancho As Double = 50#, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal NombreEstilo As String = "STANDARD", _
            Optional ByVal Rotacion As Double = 0#, _
            Optional ByVal Justify As String = "BC")

    Dim pto(0 To 2) As Double
    Dim objMText As Object
    Dim alineacion As Integer

    ' =====================================================
    ' PUNTO INSERCION
    ' =====================================================

    pto(0) = x
    pto(1) = y
    pto(2) = 0

    ' =====================================================
    ' CREAR MTEXT
    ' =====================================================

    Set objMText = acadDoc.ModelSpace.AddMText(pto, ancho, texto)

    ' =====================================================
    ' PROPIEDADES BASICAS
    ' =====================================================

    objMText.Height = Altura
    objMText.StyleName = NombreEstilo
    objMText.Rotation = Rotacion * 3.14159265358979 / 180#

    ' =====================================================
    ' CAPA
    ' =====================================================

    If Trim(NombreCapa) <> "" Then
        objMText.Layer = NombreCapa
    End If

    ' =====================================================
    ' JUSTIFICACION
    ' =====================================================

    Select Case UCase(Trim(Justify))

        Case "L":  alineacion = 0
        Case "C":  alineacion = 1
        Case "R":  alineacion = 2
        Case "A":  alineacion = 3
        Case "M":  alineacion = 4
        Case "F":  alineacion = 5
        Case "TL": alineacion = 6
        Case "TC": alineacion = 7
        Case "TR": alineacion = 8
        Case "ML": alineacion = 9
        Case "MC": alineacion = 10
        Case "MR": alineacion = 11
        Case "BL": alineacion = 12
        Case "BC": alineacion = 13
        Case "BR": alineacion = 14
        Case Else: alineacion = 0

    End Select

    objMText.AttachmentPoint = alineacion

    ' =====================================================
    ' BACKGROUND MASK
    ' =====================================================

    On Error Resume Next

    objMText.BackgroundFill = True

    ' Fill color = Drawing Background Color
    objMText.UseBackgroundColor = True

    ' Border offset factor (1.2)
    objMText.BackgroundScaleFactor = 1.2

    On Error GoTo 0

    ' =====================================================
    ' FINAL UPDATE
    ' =====================================================

    'objMText.Update

End Sub

Public Sub CrearMTexto( _
            ByVal texto As String, _
            ByVal x As Double, _
            ByVal y As Double, _
            Optional ByVal Altura As Double = 2.5, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal NombreEstilo As String = "STANDARD", _
            Optional ByVal Rotacion As Double = 0#, _
            Optional ByVal Justify As String = "BC", _
            Optional ByVal PosVertical As String = "BOT")

    Dim pto(0 To 2) As Double
    Dim objMText As Object
    Dim align As Integer

    Dim minPt As Variant
    Dim maxPt As Variant

    Dim ancho As Double
    Dim alto As Double

    Dim Dx As Double
    Dim dy As Double

    Dim basePt(0 To 2) As Double
    Dim targetPt(0 To 2) As Double

    Dim offsetY As Double
    Dim factorSeparacion As Double

    ' =====================================================
    ' FACTOR DE SEPARACION (AJUSTE REAL CAD vs VISUAL)
    ' =====================================================

    factorSeparacion = 1.5

    ' =====================================================
    ' PUNTO BASE
    ' =====================================================

    pto(0) = x
    pto(1) = y
    pto(2) = 0

    basePt(0) = x
    basePt(1) = y
    basePt(2) = 0

    ' =====================================================
    ' CREAR MTEXT
    ' =====================================================

    Set objMText = acadDoc.ModelSpace.AddMText(pto, 1#, texto)
    objMText.Width = 0

    ' =====================================================
    ' PROPIEDADES BASE
    ' =====================================================

    objMText.Height = Altura
    objMText.StyleName = NombreEstilo
    objMText.Rotation = Rotacion * 3.14159265358979 / 180#

    If Trim(NombreCapa) <> "" Then
        objMText.Layer = NombreCapa
    End If

    ' =====================================================
    ' BACKGROUND MASK
    ' =====================================================

    On Error Resume Next
    objMText.BackgroundFill = True
    objMText.UseBackgroundColor = True
    objMText.BackgroundScaleFactor = 1
    On Error GoTo 0

    ' =====================================================
    ' JUSTIFICACION
    ' =====================================================

    Select Case UCase(Trim(Justify))
        Case "TL": align = 1
        Case "TC": align = 2
        Case "TR": align = 3
        Case "ML": align = 4
        Case "MC": align = 5
        Case "MR": align = 6
        Case "BL": align = 7
        Case "BC": align = 8
        Case "BR": align = 9
        Case Else: align = 8
    End Select

    objMText.AttachmentPoint = align

    ' =====================================================
    ' GENERAR GEOMETRIA REAL
    ' =====================================================

    objMText.Update


    ' =====================================================
    ' BOUNDING BOX REAL
    ' =====================================================

    On Error Resume Next
    objMText.GetBoundingBox minPt, maxPt
    On Error GoTo 0

    ' =====================================================
    ' DIMENSION REAL
    ' =====================================================

    ancho = maxPt(0) - minPt(0)
    alto = maxPt(1) - minPt(1)

    ' =====================================================
    ' CENTRADO HORIZONTAL REAL
    ' =====================================================

    Dx = x - (minPt(0) + ancho / 2#)

    ' =====================================================
    ' DESPLAZAMIENTO VERTICAL CORREGIDO
    ' =====================================================

    If UCase(PosVertical) = "TOP" Then
        offsetY = (alto * factorSeparacion) / 2#
    Else
        offsetY = -(alto * factorSeparacion) / 2#
    End If

    dy = y - (minPt(1) + alto / 2#) + offsetY

    ' =====================================================
    ' MOVIMIENTO FINAL
    ' =====================================================

    basePt(0) = x
    basePt(1) = y
    basePt(2) = 0

    targetPt(0) = x + Dx
    targetPt(1) = y + dy
    targetPt(2) = 0

    objMText.Move basePt, targetPt

    objMText.Update

End Sub

' =========================================================
' FORMATO
' =========================================================
Public Function FormPro(ByVal valor As Integer) As String

    Dim entero As Integer
    Dim decimalPart As Integer
    
    entero = valor \ 10
    
    decimalPart = (valor Mod 10) * 10
    
    FormPro = CStr(entero) & "." & Format(decimalPart, "00")

End Function

' =========================================================
' HATCH VERTICAL
' =========================================================
Public Sub CrHatch(ByVal px As Double, ByVal py As Double)

    Dim i As Integer
    
    Dim y1 As Double
    Dim y2 As Double
    
    Dim Datos(0 To 7) As Double
    
    Dim pl As Object

    For i = 0 To 19

        y1 = i * 10
        y2 = y1 + 10

        If i Mod 2 = 0 Then
        
            Datos(0) = px - 6
            Datos(1) = py - y1
            
            Datos(2) = px - 3
            Datos(3) = py - y1
            
            Datos(4) = px - 3
            Datos(5) = py - y2
            
            Datos(6) = px - 6
            Datos(7) = py - y2
            
        Else
        
            Datos(0) = px
            Datos(1) = py - y1
            
            Datos(2) = px - 3
            Datos(3) = py - y1
            
            Datos(4) = px - 3
            Datos(5) = py - y2
            
            Datos(6) = px
            Datos(7) = py - y2
            
        End If

        Set pl = CrearPolilineaCerrada(Datos)
        
        HacerHatch pl, "SOLID", 1

    Next i

End Sub

' =========================================================
' CREAR HATCH RECTANGULAR ITERATIVO
'
' px, py  -> punto inserción
'
' x1,y1
' x2,y2
' x3,y3
' x4,y4   -> vertices relativos
'
' Patron  -> SOLID ANSI31 etc
' Capa    -> capa hatch
' Escala  -> escala hatch
' Cantidad -> numero iteraciones
' PasoY   -> desplazamiento vertical
' =========================================================
' =========================================================
' HATCH RECTANGULAR
' =========================================================
Public Sub CrHat( _
            ByVal x1 As Double, _
            ByVal y1 As Double, _
            ByVal x2 As Double, _
            ByVal y2 As Double, _
            ByVal x3 As Double, _
            ByVal y3 As Double, _
            ByVal x4 As Double, _
            ByVal y4 As Double, _
            Optional ByVal Patron As String = "SOLID", _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal escala As Double = 1#)

    Dim Datos(0 To 7) As Double
    
    Dim pl As Object

    ' =========================================
    ' VERTICES
    ' =========================================
    
    Datos(0) = x1
    Datos(1) = y1

    Datos(2) = x2
    Datos(3) = y2

    Datos(4) = x3
    Datos(5) = y3

    Datos(6) = x4
    Datos(7) = y4

    ' =========================================
    ' CREAR POLILINEA
    ' =========================================
    
    Set pl = CrearPolilineaCerrada(Datos)

    ' =========================================
    ' CERRAR
    ' =========================================
    
    pl.Closed = True
    
    pl.Update

    ' =========================================
    ' CAPA
    ' =========================================
    
    If Trim(NombreCapa) <> "" Then
    
        If Not ExisteCapa(NombreCapa) Then
            acadDoc.Layers.Add NombreCapa
        End If
        
        pl.Layer = NombreCapa
        
    End If

    ' =========================================
    ' HATCH
    ' =========================================
    
    HacerHatch pl, Patron, escala

End Sub

Public Sub CrearTextosEstratosORIGINAL( _
            ByVal px As Double, _
            ByVal py As Double, _
            Optional ByVal NumeroInicial As Integer = 1)


    
    Dim fila As Long
    
    Dim CalicataActual As Integer
    Dim CalicataAnterior As Integer
    
    Dim ContadorX As Integer
    
    Dim vals As Variant
    
    Dim cX As Double
    Dim cY As Double
    
    Dim ctX As Double
    Dim ctY As Double
    
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")



    ' =========================================
    ' HATCHS
    ' =========================================

    Dim texto As String
    Dim arr As Variant
    Dim n As Long
    Dim i As Long
    
    Dim xInicio As Double
    Dim xFin As Double
    Dim anchoTotal As Double
    Dim ancho As Double

    ' =========================================
    ' INICIALIZAR
    ' =========================================
    
    ContadorX = 0
    
    CalicataAnterior = -1

    ' =========================================
    ' RECORRER
    ' =========================================
    
    For fila = 10 To 1000

        ' =====================================
        ' VALIDAR CALICATA
        ' =====================================
        texto = Trim(UCase(CStr(ws.Cells(fila, 23).Value)))
        If IsNumeric(ws.Cells(fila, 3).Value) Then

            CalicataActual = CInt(ws.Cells(fila, 3).Value)

            ' =================================
            ' RANGO
            ' =================================
            
            If CalicataActual >= NumeroInicial _
            And CalicataActual <= 20 Then

                ' =============================
                ' CAMBIO DE CALICATA
                ' =============================
                
                If CalicataActual <> CalicataAnterior Then
                
                    ContadorX = ContadorX + 1
                    
                    CalicataAnterior = CalicataActual
                    
                End If

                ' =============================
                ' VALIDAR TEXTO ESTRATO
                ' =============================
                
                    ' =========================
                    ' POSICION X
                    ' =========================
                    
                    ctX = px + ContadorX * 30 - 15 + 64

                    ' =========================
                    ' POSICION Y
                    ' CENTRO DEL ESTRATO
                    ' =========================
                    
                    ctY = py - 4.5
                    


                    Call CrearTexto( _
                            "C-" & CStr(ContadorX), _
                            ctX, _
                            ctY, _
                            3, _
                            "TEXTOS", _
                            "STANDARD", _
                            0, _
                            "BC")

                ' =============================
                ' VALIDAR TEXTO ESTRATO
                ' =============================
                
                If Trim(CStr(ws.Cells(fila, 5).Value)) <> "" Then

                    ' =========================
                    ' OBTENER PROFUNDIDADES
                    ' =========================
                    
                    vals = ObtenerRangoProfundidad(ws.Cells(fila, 6))

                    ' vals(0) = anterior inicio
                    ' vals(1) = anterior fin
                    ' vals(2) = actual inicio
                    ' vals(3) = actual fin

                    ' =========================
                    ' POSICION X
                    ' =========================
                    
                    cX = px + ContadorX * 30 - 15 + 64

                    ' =========================
                    ' POSICION Y
                    ' CENTRO DEL ESTRATO
                    ' =========================
                    
                    cY = py - ((vals(2) + vals(3)) / 2) * 100 - 5

                    ' =========================
                    ' GUARDAR / EXCEL
                    ' =========================
                    
                    'ws.Cells(fila, 7).Value = cX
                    
                    'ws.Cells(fila, 8).Value = cY

                    ' =========================
                    ' CREAR TEXTO
                    ' =========================
                            
                            ' ---
                    'Call HatSTR( _
                            'px + 64 + (CalicataActual - 1) * 30, _
                           ' py - vals(2) * 100 - 5, _
                           ' px + 64 + (CalicataActual) * 30, _
                           ' py - vals(2) * 100 - 5, _
                          '  px + 64 + (CalicataActual) * 30, _
                           ' py - vals(3) * 100 - 5, _
                           ' px + 64 + (CalicataActual - 1) * 30, _
                          '  py - vals(3) * 100 - 5, _
                          '  ws.Cells(fila, 23), _
                            ws.Cells(fila, 23))
                          '
                    'If texto = "" Then
                     '   Exit Sub
                    'End If
                        ' =====================================================
                        ' POSICION BASE
                        ' =====================================================
                        
                        xInicio = px + 64 + (CalicataActual - 1) * 30
                        xFin = px + 64 + (CalicataActual) * 30
                        anchoTotal = xFin - xInicio
                        
                        ' =====================================================
                        ' VALIDAR SI TIENE MULTIPLES PATRONES
                        ' =====================================================
                        
                        If InStr(texto, "-") > 0 Then
                        
                            arr = Split(texto, "-")
                            n = UBound(arr) - LBound(arr) + 1
                        
                            ancho = anchoTotal / n
                        
                            For i = 0 To n - 1
                        
                                Call HatSTR( _
                                    xInicio + (i * ancho), _
                                    py - vals(2) * 100 - 5, _
                                    xInicio + ((i + 1) * ancho), _
                                    py - vals(2) * 100 - 5, _
                                    xInicio + ((i + 1) * ancho), _
                                    py - vals(3) * 100 - 5, _
                                    xInicio + (i * ancho), _
                                    py - vals(3) * 100 - 5, _
                                    Trim(arr(i)), _
                                    Trim(arr(i)))
                        
                            Next i
                        
                        Else
                        
                            ' =================================================
                            ' SOLO UN PATRON
                            ' =================================================
                        
                            Call HatSTR( _
                                xInicio, _
                                py - vals(2) * 100 - 5, _
                                xFin, _
                                py - vals(2) * 100 - 5, _
                                xFin, _
                                py - vals(3) * 100 - 5, _
                                xInicio, _
                                py - vals(3) * 100 - 5, _
                                texto, _
                                texto)
                        
                        End If
                        
                    Call CrearMTexto( _
                            CStr(ws.Cells(fila, 23).Value), _
                            cX, _
                            cY, _
                            3, _
                            "TEXTOS", _
                            "STANDARD", _
                            0, _
                            "BC", _
                            "TOP")
                            
                    Call CrearMTexto( _
                            CStr(ws.Cells(fila, 24).Value), _
                            cX, _
                            cY, _
                            3, _
                            "TEXTOS", _
                            "STANDARD", _
                            0, _
                            "TC", _
                            "BOT")
                            
                    DibujarLinea _
                            px + 64 + (CalicataActual - 1) * 30, _
                            py - vals(3) * 100 - 5, _
                            px + 64 + (CalicataActual) * 30, _
                            py - vals(3) * 100 - 5
                            

                End If

            End If

        End If

    Next fila

End Sub
Public Sub CrearTextosEstratos( _
            ByVal px As Double, _
            ByVal py As Double, _
            Optional ByVal NumeroInicial As Integer = 1, _
            Optional ByVal Numero As Integer = 1)

    Dim fila As Long
    
    Dim CalicataActual As Integer
    Dim CalicataAnterior As Integer
    
    Dim ContadorX As Integer
    
    Dim vals As Variant
    
    Dim cX As Double
    Dim cY As Double
    
    Dim ctX As Double
    Dim ctY As Double
    
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")

    ' =========================================
    ' COLUMNAS DINAMICAS
    ' =========================================
    
    Dim ColProf As Long
    Dim ColEstrato As Long
    Dim ColDesc As Long

    ' =========================================
    ' VALIDAR NUMERO INICIAL
    ' =========================================
    
    If NumeroInicial < 1 Then NumeroInicial = 1

    ' =========================================
    ' DESPLAZAMIENTO DE COLUMNAS
    ' =========================================
    
    ColProf = 6
    ColEstrato = 23
    ColDesc = 24

    ' =========================================
    ' VARIABLES HATCH
    ' =========================================
    
    Dim texto As String
    Dim arr As Variant
    Dim n As Long
    Dim i As Long
    
    Dim xInicio As Double
    Dim xFin As Double
    Dim anchoTotal As Double
    Dim ancho As Double

    ' =========================================
    ' INICIALIZAR
    ' =========================================
    
    ContadorX = 0
    CalicataAnterior = -1

    ' =========================================
    ' RECORRER
    ' =========================================
    
    For fila = 10 To 1000

        ' =====================================
        ' VALIDAR CALICATA
        ' =====================================
        
        If IsNumeric(ws.Cells(fila, 3).Value) Then

            CalicataActual = CInt(ws.Cells(fila, 3).Value)

            ' =================================
            ' RANGO
            ' =================================
            
            If CalicataActual >= Numero _
            And CalicataActual < Numero + 20 Then

                ' =============================
                ' CAMBIO DE CALICATA
                ' =============================
                
                If CalicataActual <> CalicataAnterior Then
                
                    ContadorX = ContadorX + 1
                    CalicataAnterior = CalicataActual
                    
                    ' =========================
                    ' POSICION X
                    ' =========================
                    
                    ctX = px + ContadorX * 30 - 15 + 64

                    ' =========================
                    ' POSICION Y
                    ' =========================
                    
                    ctY = py - 4.5

                    ' =========================
                    ' TITULO CALICATA
                    ' =========================
                    
                    Dim NumeroVisual As Long
                    
                    ' =====================================
                    ' NUMERO VISUAL SEGUN BLOQUE
                    ' =====================================
                    
                    NumeroVisual = (Numero - 1) + ContadorX
                    
                    Call CrearTexto( _
                            "C-" & CStr(NumeroVisual), _
                            ctX, _
                            ctY, _
                            3, _
                            "TEXTOS", _
                            "STANDARD", _
                            0, _
                            "BC")

                End If

                ' =====================================
                ' VALIDAR PROFUNDIDAD
                ' =====================================
                
                If Trim(CStr(ws.Cells(fila, ColProf).Value)) = "" Then
                    GoTo SiguienteFila
                End If

                ' =====================================
                ' VALIDAR TEXTO ESTRATO
                ' =====================================
                
                texto = Trim(UCase(CStr(ws.Cells(fila, ColEstrato).Value)))

                If texto = "" Then
                    GoTo SiguienteFila
                End If

                ' =====================================
                ' OBTENER PROFUNDIDADES
                ' =====================================
                
                vals = ObtenerRangoProfundidad(ws.Cells(fila, ColProf))

                ' vals(0) = anterior inicio
                ' vals(1) = anterior fin
                ' vals(2) = actual inicio
                ' vals(3) = actual fin

                ' =====================================
                ' POSICION X
                ' =====================================
                
                cX = px + ContadorX * 30 - 15 + 64

                ' =====================================
                ' POSICION Y
                ' =====================================
                
                cY = py - ((vals(2) + vals(3)) / 2) * 100 - 5

                ' =====================================================
                ' POSICION BASE
                ' =====================================================
                
                xInicio = px + 64 + (ContadorX - 1) * 30
                xFin = px + 64 + ContadorX * 30
                
                anchoTotal = xFin - xInicio

                ' =====================================================
                ' MULTIPLES PATRONES
                ' =====================================================
                
                If InStr(texto, "-") > 0 Then
                
                    arr = Split(texto, "-")
                    n = UBound(arr) - LBound(arr) + 1
                
                    ancho = anchoTotal / n
                
                    For i = 0 To n - 1
                
                        Call HatSTR( _
                            xInicio + (i * ancho), _
                            py - vals(2) * 100 - 5, _
                            xInicio + ((i + 1) * ancho), _
                            py - vals(2) * 100 - 5, _
                            xInicio + ((i + 1) * ancho), _
                            py - vals(3) * 100 - 5, _
                            xInicio + (i * ancho), _
                            py - vals(3) * 100 - 5, _
                            Trim(arr(i)), _
                            Trim(arr(i)))
                
                    Next i
                
                Else
                
                    ' =============================================
                    ' SOLO UN PATRON
                    ' =============================================
                
                    Call HatSTR( _
                        xInicio, _
                        py - vals(2) * 100 - 5, _
                        xFin, _
                        py - vals(2) * 100 - 5, _
                        xFin, _
                        py - vals(3) * 100 - 5, _
                        xInicio, _
                        py - vals(3) * 100 - 5, _
                        texto, _
                        texto)
                
                End If

                ' =====================================
                ' TEXTO PRINCIPAL
                ' =====================================
                
                Call CrearMTexto( _
                        CStr(ws.Cells(fila, ColEstrato).Value), _
                        cX, _
                        cY, _
                        3, _
                        "TEXTOS", _
                        "STANDARD", _
                        0, _
                        "BC", _
                        "TOP")

                ' =====================================
                ' TEXTO SECUNDARIO
                ' =====================================
                
                If Trim(CStr(ws.Cells(fila, ColDesc).Value)) <> "" Then

                    Call CrearMTexto( _
                            CStr(ws.Cells(fila, ColDesc).Value), _
                            cX, _
                            cY, _
                            3, _
                            "TEXTOS", _
                            "STANDARD", _
                            0, _
                            "TC", _
                            "BOT")

                End If

                ' =====================================
                ' LINEA INFERIOR
                ' =====================================
                
                DibujarLinea _
                        xInicio, _
                        py - vals(3) * 100 - 5, _
                        xFin, _
                        py - vals(3) * 100 - 5

            End If

        End If

SiguienteFila:
    Next fila

End Sub

Public Sub CrearPRINT( _
            ByVal px As Double, _
            ByVal py As Double, _
            Optional ByVal NumeroInicial As Integer = 1)

    Dim xIzq, xDer, ySup, yInf, xxIzq, xxDer, yySup, yyInf As Double
    Dim fila As Long
    Dim i As Integer
    Dim j As Integer
    
    Dim CalicataActual As Integer
    Dim CalicataAnterior As Integer
    
    Dim ContadorX As Integer
    
    Dim vals As Variant
    
    Dim cX As Double
    Dim cY As Double
    
    Dim ctX As Double
    Dim ctY As Double
    
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")
    Dim wss As Worksheet
    Set wss = ThisWorkbook.Worksheets("PE_PRINT")
    
        ' =====================================================
    ' BASE
    ' =====================================================
    
    xIzq = px
    xDer = px + 664
    
    ySup = py - 220
    yInf = py - 220


    ' HORIZONTALES
    
    DibujarLinea xIzq, ySup, xDer, ySup
    
    ' =========================================
    ' RECORRER
    ' =========================================
    xxIzq = px + 34
    xxDer = px + 664
    
    yySup = py
    yyInf = py - 212
    
    For fila = 1 To 40
    
        ' =============================
        ' LINEA
        ' =============================
        DibujarLinea xIzq, ySup - 5 * fila, xDer, ySup - 5 * fila
    
        ' =============================
        ' TEXTO
        ' =============================
        CrearTexto _
            wss.Cells(4 + fila, 2), _
            xxIzq - 32, _
            yySup - 5 * fila - 220, _
            2.5, _
            "TEXTOS", _
            "Standard", _
            0, _
            "BL"
            
         'CrearTexto _
            wss.Cells(4 + fila, 7), _
                xxIzq + 36 + (1 - 1) * 30, _
                yySup - (1 * 5) - 220, _
            2.5, _
            "TEXTOS", _
            "Standard", _
            0, _
            "BL"
    
    Next fila
    
    ' =====================================================
    ' VERTICALES INTERNAS
    ' =====================================================
        ' =====================================================
    ' AREA INTERNA
    ' =====================================================
    

    
    DibujarLinea _
            xxIzq - 34, _
            yySup - 220, _
            xxIzq - 34, _
            yySup - 220 - 5 * 40
            
    For i = 1 To 21
    
        DibujarLinea _
            xxIzq + i * 30, _
            yySup - 220, _
            xxIzq + i * 30, _
            yySup - 220 - 5 * 40
            
    Next i

    Dim ColBase As Long
    Dim ColLectura As Long
    
    Dim ValorCelda As Variant
    Dim TextoFinal As String
    
    ' =====================================================
    ' VALIDAR NUMERO INICIAL
    ' =====================================================
    If NumeroInicial < 1 Then NumeroInicial = 1
    
    ' =====================================================
    ' COLUMNA BASE SEGUN NUMERO INICIAL
    ' =====================================================
    ColBase = 6 + ((NumeroInicial - 1))
    
    For i = 1 To 20
    
        ColLectura = ColBase + i
    
        For j = 1 To 40
    
            ' =========================================
            ' VALIDAR SI LA COLUMNA EXISTE
            ' =========================================
            If ColLectura <= wss.Columns.Count Then
    
                ValorCelda = wss.Cells(4 + j, ColLectura).Value
    
                ' =========================================
                ' SI ESTA VACIO -> NO HACER NADA
                ' =========================================
                If Trim(CStr(ValorCelda)) <> "" Then
    
                    ' =====================================
                    ' FILAS TEXTO DIRECTO
                    ' =====================================
                    If j = 1 Or j = 2 Or j = 5 Or j = 17 Or j = 29 Then
    
                        TextoFinal = CStr(wss.Cells(4 + j, ColLectura).Text)
    
                    Else
    
                        TextoFinal = VFor(wss.Cells(4 + j, ColLectura))
    
                    End If
    
                    ' =====================================
                    ' CREAR TEXTO
                    ' =====================================
                    CrearTexto _
                            TextoFinal, _
                            xxIzq + 45 + (i - 1) * 30, _
                            yySup - (j * 5) - 220 + 1, _
                            2.5, _
                            "TEXTOS", _
                            "Standard", _
                            0, _
                            "C"
    
                End If
    
            End If
    
        Next j
    
    Next i
End Sub

Public Function ObtenerRangoProfundidad(ByVal Celda As Range) As Variant

    Dim TextoActual As String
    Dim TextoAnterior As String
    
    Dim partesActual() As String
    Dim partesAnterior() As String
    
    Dim resultados(0 To 3) As Double

    ' =========================================
    ' INICIALIZAR
    ' =========================================
    
    resultados(0) = 0
    resultados(1) = 0
    resultados(2) = 0
    resultados(3) = 0

    ' =========================================
    ' CELDA ACTUAL
    ' =========================================
    
    TextoActual = Trim(CStr(Celda.Text))

    ' =========================================
    ' VALIDAR SI EXISTE "-"
    ' =========================================
    
    If InStr(1, TextoActual, "-") > 0 Then

        partesActual = Split(TextoActual, "-")

        If UBound(partesActual) >= 1 Then

            If IsNumeric(Replace(Trim(partesActual(0)), ",", ".")) Then
            
                resultados(2) = val(Replace(Trim(partesActual(0)), ",", "."))
                
            End If

            If IsNumeric(Replace(Trim(partesActual(1)), ",", ".")) Then
            
                resultados(3) = val(Replace(Trim(partesActual(1)), ",", "."))
                
            End If

        End If

    End If

    ' =========================================
    ' CELDA SUPERIOR
    ' =========================================
    
    If Celda.Row > 1 Then

        TextoAnterior = Trim(CStr(Celda.OFFSET(-1, 0).Text))

        ' =====================================
        ' VALIDAR SI EXISTE "-"
        ' =====================================
        
        If InStr(1, TextoAnterior, "-") > 0 Then

            partesAnterior = Split(TextoAnterior, "-")

            If UBound(partesAnterior) >= 1 Then

                If IsNumeric(Replace(Trim(partesAnterior(0)), ",", ".")) Then
                
                    resultados(0) = val(Replace(Trim(partesAnterior(0)), ",", "."))
                    
                End If

                If IsNumeric(Replace(Trim(partesAnterior(1)), ",", ".")) Then
                
                    resultados(1) = val(Replace(Trim(partesAnterior(1)), ",", "."))
                    
                End If

            End If

        End If

    End If

    ObtenerRangoProfundidad = resultados

End Function


Private Sub btnDClick()
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")

    ' =========================================
    ' INICIALIZAR
    ' =========================================
    
    Dim vals As Variant
    
    vals = ObtenerRangoProfundidad(ws.Cells(11, 6))
    
                        'ws.Cells(1, 6).Value = vals(0)
                        ws.Cells(2, 6).Value = vals(1)
                        
                        ws.Cells(3, 6).Value = vals(2)
                        ws.Cells(4, 6).Value = vals(3)
End Sub




' =========================================================
' CATALOGO PATRONES
' =========================================================
Public Function ObtenerConfiguracionPatron( _
                    ByVal codigo As Variant) As tPatron

    Dim p As tPatron

    Dim cod As String

    cod = NormalizarCodigoPatron(codigo)

    Select Case cod
    ' ROCAS -------------------------
        Case "ROCA SANA"

            p.NombreReal = "BRICK"
            p.escala = 0.75
            p.Angulo = 0#
            
        Case "ROCA"

            p.NombreReal = "GRAVEL"
            p.escala = 0.85
            p.Angulo = 0#
            
        Case "ENROCADO"

            p.NombreReal = "GRAVEL"
            p.escala = 0.85
            p.Angulo = 0#
            
        Case "ROCA FRACTURADA"

            p.NombreReal = "PER-OLOH,_O"
            p.escala = 2.5
            p.Angulo = 315#
            
    ' SUELOS ALTAMENTE ORGANICOS -------------------------
    
        Case "PT"

            p.NombreReal = "DESBROCE"
            p.escala = 10#
            p.Angulo = 0#

    ' LIMOS Y ARCILLAS (LL>50) -------------------------
    
        Case "OH"

            p.NombreReal = "PER-OLOH"
            p.escala = 3.5
            p.Angulo = 315#

        Case "CH"

            p.NombreReal = "PER-CH"
            p.escala = 2#
            p.Angulo = 0#

            ' LIMO INORGÁNICO DE ALTA PLASTICIDAD
        Case "MH"

            p.NombreReal = "PER-MH"
            p.escala = 2.7
            p.Angulo = 0#
            
    ' LIMOS Y ARCILLAS (LL<50) -------------------------
            ' LIMO INORGÁNICO DE ALTA PLASTICIDAD
            
        Case "OL"

            p.NombreReal = "PER-OLOH"
            p.escala = 2#
            p.Angulo = 0#
            
        Case "CL"

            p.NombreReal = "PER-MLCL"
            p.escala = 0.6
            p.Angulo = 315#
            
        Case "ML"

            p.NombreReal = "PER-MLCL"
            p.escala = 0.6
            p.Angulo = 0#
            
    ' ARENAS Y SUELOS ARENOSO -----------------------
        Case "SC"

            p.NombreReal = "PER-SMSC"
            p.escala = 0.6
            p.Angulo = 315#
            
        Case "SM"

            p.NombreReal = "PER-SMSC"
            p.escala = 0.6
            p.Angulo = 0#
            
        Case "SP"

            p.NombreReal = "PER-SP"
            p.escala = 2#
            p.Angulo = 45#
            
        Case "SW"

            p.NombreReal = "PER-SW"
            p.escala = 0.06
            p.Angulo = 0#
            
     ' GRAVAS Y SUELOS GRAVOSOS -----------------------
     
        Case "GC"

            p.NombreReal = "PER-GMGC"
            p.escala = 0.6
            p.Angulo = 315#
      
        Case "GM"

            p.NombreReal = "PER-GMGC"
            p.escala = 0.6
            p.Angulo = 0#

        Case "GP"

            p.NombreReal = "PER-GP"
            p.escala = 1.11
            p.Angulo = 35#

        Case "GW"

            p.NombreReal = "PER-GW"
            p.escala = 1.11
            p.Angulo = 35#

        Case Else

            p.NombreReal = "SOLID"
            p.escala = 1#
            p.Angulo = 0#

    End Select

    ObtenerConfiguracionPatron = p

End Function

Public Sub HatSTR( _
            ByVal x1 As Double, _
            ByVal y1 As Double, _
            ByVal x2 As Double, _
            ByVal y2 As Double, _
            ByVal x3 As Double, _
            ByVal y3 As Double, _
            ByVal x4 As Double, _
            ByVal y4 As Double, _
            Optional ByVal CodigoPatron As Variant = "DESBROCE", _
            Optional ByVal NombreCapa As String = "")

    On Error GoTo ErrHandler

    Dim Datos(0 To 7) As Double

    Dim pl As Object
    Dim hatchObj As Object

    Dim cfg As tPatron

    Dim cod As String

    ' =====================================================
    ' NORMALIZAR CODIGO
    ' =====================================================

    cod = NormalizarCodigoPatron(CodigoPatron)

    ' =====================================================
    ' CATALOGO
    ' =====================================================

    cfg = ObtenerConfiguracionPatron(cod)

    ' =====================================================
    ' VALIDACION
    ' =====================================================

    If Trim(cfg.NombreReal) = "" Then

        MsgBox "Patrón no válido: " & cod, vbExclamation

        Exit Sub

    End If

    ' =====================================================
    ' VERTICES
    ' =====================================================

    Datos(0) = x1
    Datos(1) = y1

    Datos(2) = x2
    Datos(3) = y2

    Datos(4) = x3
    Datos(5) = y3

    Datos(6) = x4
    Datos(7) = y4

    ' =====================================================
    ' CREAR POLILINEA
    ' =====================================================

    Set pl = CrearPolilineaCerrada(Datos)

    pl.Closed = True

    pl.Update

    ' =====================================================
    ' ASEGURAR CAPA DEFPOINTS
    ' =====================================================

    If Not ExisteCapa("Defpoints") Then

        acadDoc.Layers.Add "Defpoints"

    End If

    ' =====================================================
    ' POLILINEA AUXILIAR
    ' =====================================================

    pl.Layer = "Defpoints"

    ' =====================================================
    ' CREAR CAPA HATCH
    ' =====================================================

    If Trim(NombreCapa) <> "" Then

        If Not ExisteCapa(NombreCapa) Then

            acadDoc.Layers.Add NombreCapa

        End If

    End If

    ' =====================================================
    ' DEBUG
    ' =====================================================

    'MsgBox _
        "Código normalizado: " & cod & vbCrLf & _
        "Patrón real: " & cfg.NombreReal & vbCrLf & _
        "Escala: " & cfg.Escala & vbCrLf & _
        "Ángulo: " & cfg.Angulo & vbCrLf & _
        "Layer Hatch: " & NombreCapa, _
        vbInformation, _
        "DEBUG HATCH"

    ' =====================================================
    ' HATCH
    ' =====================================================

    Set hatchObj = HacerHatch( _
                        pl, _
                        cfg.NombreReal, _
                        cfg.escala, _
                        NombreCapa)

    ' =====================================================
    ' ROTACION
    ' =====================================================

    If Not hatchObj Is Nothing Then

        hatchObj.PatternAngle = _
            cfg.Angulo * 0.0174532925199

        hatchObj.Evaluate

        hatchObj.Update

    End If

    Exit Sub

' =====================================================
' ERROR
' =====================================================

ErrHandler:

    MsgBox _
        "Error HatSTR: " & Err.Description, _
        vbCritical

End Sub

' =========================================================
' BOTON
' =========================================================
Private Sub btnaDibujar_Click()

    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")
    
    On Error GoTo ErrHandler

    Call ConectarAutoCAD

    Dim pt As Variant

    Dim x As Double
    Dim y As Double

    Dim ancho As Double
    Dim alto As Double

    ' =========================================
    ' PARAMETROS
    ' =========================================

    ancho = 30#
    alto = 1.5

    ' =========================================
    ' PUNTO INSERCION
    ' =========================================

    pt = acadDoc.Utility.GetPoint(, _
            "Seleccione punto de inserción: ")

    x = CDbl(pt(0))
    y = CDbl(pt(1))

    ' =========================================
    ' RECTANGULO CON HATCH
    ' =========================================
    '
    '      x1,y1 ------------ x2,y2
    '         |                  |
    '         |                  |
    '      x4,y4 ------------ x3,y3
    '
    ' =========================================

    Call HatSTR( _
            x, _
            y, _
            x + ancho, _
            y, _
            x + ancho, _
            y - alto, _
            x, _
            y - alto, _
            ws.Cells(13, 23), _
            ws.Cells(13, 23))

    'ZoomExtents

    Exit Sub

ErrHandler:

    MsgBox "Error: " & Err.Description, vbCritical

End Sub


Private Function NormalizarCodigoPatron( _
                    ByVal v As Variant) As String

    Dim Txt As String

    On Error Resume Next

    ' =====================================
    ' SI ES RANGE
    ' =====================================

    If TypeName(v) = "Range" Then

        Txt = CStr(v.Value)

    Else

        Txt = CStr(v)

    End If

    Txt = Trim(UCase(Txt))

    ' =====================================
    ' ELIMINAR PREFIJO
    ' =====================================

    Txt = Replace(Txt, "PER-", "")

    NormalizarCodigoPatron = Txt

End Function

Private Sub btnD_Click()

    On Error GoTo ErrHandler

    Dim ws As Worksheet
    Set ws = ThisWorkbook.Worksheets("Resumen")

    Call ConectarAutoCAD

    Dim pt As Variant

    Dim x As Double
    Dim y As Double

    Dim anchoTotal As Double
    Dim alto As Double

    Dim texto As String
    Dim arr() As String

    Dim n As Long
    Dim i As Long

    Dim x1 As Double, x2 As Double

    ' =====================================================
    ' PARAMETROS
    ' =====================================================

    anchoTotal = 30#
    alto = 1.5

    ' =====================================================
    ' PUNTO
    ' =====================================================

    pt = acadDoc.Utility.GetPoint(, _
            "Seleccione punto de inserción: ")

    x = CDbl(pt(0))
    y = CDbl(pt(1))

    ' =====================================================
    ' LECTURA CELDA
    ' =====================================================

    texto = Trim(UCase(CStr(ws.Cells(10, 23).Value)))

    If texto = "" Then
        MsgBox "Celda vacía", vbExclamation
        Exit Sub
    End If

    ' =====================================================
    ' SPLIT PATRONES
    ' =====================================================

    arr = Split(texto, "-")
    n = UBound(arr) - LBound(arr) + 1

    ' =====================================================
    ' ANCHO POR PATRON
    ' =====================================================

    Dim ancho As Double
    ancho = anchoTotal / n

    ' =====================================================
    ' LOOP HATCH
    ' =====================================================

    For i = 0 To n - 1

        x1 = x + (i * ancho)
        x2 = x + ((i + 1) * ancho)

        Call HatSTR( _
                x1, _
                y, _
                x2, _
                y, _
                x2, _
                y - alto, _
                x1, _
                y - alto, _
                Trim(arr(i)), _
                "ESTRATOS")

    Next i

    Exit Sub

ErrHandler:

    MsgBox "Error: " & Err.Description, vbCritical

End Sub


Public Function LeerTextoCelda(ByVal Celda As Range) As String

    On Error Resume Next

    Dim v As Variant

    v = Celda.Text   ' <-- VALOR VISIBLE (NO VALUE)

    If IsError(v) Then
        LeerTextoCelda = ""
    Else
        LeerTextoCelda = Trim(CStr(v))
    End If

    On Error GoTo 0

End Function

Public Sub CrearTextoSeguro( _
            ByVal Celda As Range, _
            ByVal x As Double, _
            ByVal y As Double, _
            ByVal Altura As Double, _
            ByVal Capa As String, _
            ByVal Estilo As String, _
            ByVal Rotacion As Double, _
            ByVal Justify As String)

    Dim Txt As String

    Txt = LeerTextoCelda(Celda)

    ' =========================
    ' VALIDACION VACIO
    ' =========================

    If Len(Txt) = 0 Then Exit Sub

    ' =========================
    ' CREAR TEXTO
    ' =========================

    Call CrearMText(Txt, x, y, Altura, Capa, Estilo, Rotacion, Justify)

End Sub

Sub btnDr_Click()

    Call ConectarAutoCAD
    
    Dim pt As Variant
    Dim px, py As Double
    Dim i, j As Integer
    
    Dim xIzq As Double
    Dim xDer As Double
    Dim ySup As Double
    Dim yInf As Double
    
    Dim yySup As Double
    Dim yyInf As Double

    Dim xxIzq As Double
    Dim xxDer As Double
    
    
    pt = acadDoc.Utility.GetPoint(, "Seleccione punto de inserción: ")
    
     px = CDbl(pt(0))
     py = CDbl(pt(1))
        Dim wss As Worksheet
    Set wss = ThisWorkbook.Worksheets("PE_PRINT")

  ' =====================================================
    ' BASE
    ' =====================================================
    
    xIzq = px
    xDer = px + 664
    
    ySup = py - 220
    yInf = py - 220


    ' HORIZONTALES
    
    DibujarLinea xIzq, ySup, xDer, ySup
    
    ' =========================================
    ' RECORRER
    ' =========================================
    xxIzq = px + 34
    xxDer = px + 664
    
    yySup = py
    yyInf = py - 212
        
    For i = 1 To 20

        For j = 1 To 42
    
            CrearTexto _
                wss.Cells(4 + j, 1 + i), _
                xxIzq + 36 + (i - 1) * 30, _
                yySup - (j * 5) - 220, _
                2.5, _
                "TEXTOS", _
                "Standard", _
                0, _
                "BL"
    
        Next j
    
    Next i

End Sub

Public Function PatronValido(ByVal Nombre As String) As String

    Dim testHatch As Object

    On Error Resume Next

    Set testHatch = acadDoc.ModelSpace.AddHatch(0, Nombre, True)

    If Err.Number <> 0 Then
        Err.Clear
        PatronValido = "SOLID"
    Else
        testHatch.Delete
        PatronValido = Nombre
    End If

End Function

' =========================================================
' VFOR
' - Devuelve el TEXTO VISUAL de Excel
' - Si es número -> redondea visualmente a 2 decimales
' - Si es texto -> mantiene formato visual
' =========================================================
Public Function VFor(ByVal Celda As Range) As String

    Dim v As Variant

    v = Celda.Value

    ' =========================================
    ' NUMEROS
    ' =========================================
    If IsNumeric(v) Then

        If Trim(CStr(v)) <> "" Then

            VFor = Format(Round(CDbl(v), 2), "0.00")

        Else

            VFor = ""

        End If

    Else

        ' =========================================
        ' TEXTO VISUAL EXACTO
        ' =========================================
        VFor = Trim(CStr(Celda.Text))

    End If

End Function

' =========================================================
' CREAR TEXTO SEGURO
' - Respeta el texto VISUAL de Excel
' - Mantiene formatos:
'       12.00
'       15%
'       1,250.50
'       fechas
'       etc.
' =========================================================
' =========================================================
' CREAR TEXTO SEGURO
' =========================================================
Public Sub CrTextoS( _
            ByVal Celda As Range, _
            ByVal x As Double, _
            ByVal y As Double, _
            ByVal Altura As Double, _
            ByVal Capa As String, _
            ByVal Estilo As String, _
            ByVal Rotacion As Double, _
            ByVal Justify As String)

    Dim Txt As String

    ' =========================================
    ' TEXTO VISUAL EXACTO DE EXCEL
    ' =========================================
    On Error Resume Next

    Txt = CStr(Celda.Text)

    On Error GoTo 0

    Txt = Trim(Txt)

    ' =========================================
    ' VALIDAR VACIO
    ' =========================================
    If Txt = "" Then Exit Sub

    ' =========================================
    ' CREAR TEXTO
    ' =========================================
    CrearMText _
            Txt, _
            CDbl(x), _
            CDbl(y), _
            CDbl(Altura), _
            CStr(Capa), _
            CStr(Estilo), _
            CDbl(Rotacion), _
            CStr(Justify)

End Sub

Public Function ObtenerFilaCalicata( _
                ByRef NumeroInicial As Long, _
                Optional ByVal FilaInicio As Long = 10, _
                Optional ByVal FilaFin As Long = 1000) As Long

    Dim ws As Worksheet
    
    Dim Resp As String
    
    Dim fila As Long
    
    Set ws = ThisWorkbook.Worksheets("Resumen")

    ' =====================================================
    ' INICIALIZAR
    ' =====================================================
    
    ObtenerFilaCalicata = -1
    NumeroInicial = 1

    ' =====================================================
    ' PEDIR NUMERO DESDE AUTOCAD
    ' =====================================================
    
    On Error Resume Next

    Resp = acadDoc.Utility.GetString( _
                False, _
                vbCrLf & _
                "Ingrese número inicial de calicata <1>: ")

    If Err.Number <> 0 Then
        Exit Function
    End If

    On Error GoTo 0

    Resp = Trim(CStr(Resp))

    ' =====================================================
    ' VACIO -> 1
    ' =====================================================
    
    If Resp = "" Then
        Resp = "1"
    End If

    ' =====================================================
    ' TEXTO -> 1
    ' =====================================================
    
    If Not IsNumeric(Resp) Then
        Resp = "1"
    End If

    ' =====================================================
    ' CONVERTIR
    ' =====================================================
    
    NumeroInicial = CLng(Resp)

    ' =====================================================
    ' VALIDAR MINIMO
    ' =====================================================
    
    If NumeroInicial < 1 Then
        NumeroInicial = 1
    End If

    ' =====================================================
    ' MENSAJE
    ' =====================================================
    
    acadDoc.Utility.Prompt vbCrLf & _
        "NumeroInicial tomado: " & NumeroInicial

    ' =====================================================
    ' BUSCAR FILA
    ' =====================================================
    
    For fila = FilaInicio To FilaFin

        If IsNumeric(ws.Cells(fila, 3).Value) Then

            If CLng(ws.Cells(fila, 3).Value) = NumeroInicial Then

                ' =========================================
                ' ASIGNAR RESULTADO
                ' =========================================
                
                ObtenerFilaCalicata = fila

                ' =========================================
                ' GUARDAR EN EXCEL
                ' =========================================
                
                ws.Cells(1, 1).Value = ObtenerFilaCalicata
                ws.Cells(1, 2).Value = NumeroInicial

                ' =========================================
                ' MENSAJE
                ' =========================================
                
                acadDoc.Utility.Prompt vbCrLf & _
                    "Fila encontrada: " & fila & _
                    " | Valor columna C: " & _
                    ws.Cells(fila, 3).Value

                Exit Function

            End If

        End If

    Next fila

    ' =====================================================
    ' NO ENCONTRADO
    ' =====================================================
    
    MsgBox "No se encontró la calicata C-" & _
           NumeroInicial & _
           " en la columna C.", _
           vbExclamation, _
           "CALICATA NO ENCONTRADA"

    ' =====================================================
    ' GUARDAR RESULTADO
    ' =====================================================
    
   ' ws.Cells(1, 1).Value = -1
    'ws.Cells(1, 2).Value = NumeroInicial

End Function

' =====================================================================
' VALIDAR CANCELACION AUTOCAD
' =====================================================================

Public Function EsCanceladoAutoCAD() As Boolean

    Select Case Err.Number
    
        Case -2145320853     ' ESC / CANCEL
            EsCanceladoAutoCAD = True
            
        Case -2147352567     ' Automation error
            EsCanceladoAutoCAD = True
            
        Case Else
            EsCanceladoAutoCAD = False
            
    End Select

    Err.Clear

End Function
