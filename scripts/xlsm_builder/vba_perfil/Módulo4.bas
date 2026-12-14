Attribute VB_Name = "Módulo4"
Option Explicit

Public acadApp As Object
Public acadDoc As Object

' =========================================================
' CONEXION AUTOCAD
' =========================================================
Public Sub ConectarAutoCAD()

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

    On Error GoTo 0

End Sub

' =========================================================
' BOTON PRINCIPAL
' =========================================================
Public Sub btnDibujar_Click()

    Call ConectarAutoCAD

    Dim pt As Variant

    pt = acadDoc.Utility.GetPoint(, _
            "Seleccione punto de inserción: ")

    ' =========================================
    ' BLOQUEAR REGEN
    ' =========================================
    
    acadDoc.SetVariable "REGENMODE", 0

    ' =========================================
    ' DIBUJAR
    ' =========================================
    
    CrearBaseSenal _
            CDbl(pt(0)), _
            CDbl(pt(1))

    CrearTextosEstratos _
            CDbl(pt(0)), _
            CDbl(pt(1))

    ' =========================================
    ' REGENERAR SOLO 1 VEZ
    ' =========================================
    
    acadDoc.Regen True
    
    acadDoc.SetVariable "REGENMODE", 1

    MsgBox "Proceso terminado"

End Sub

' =========================================================
' EXISTE CAPA
' =========================================================
Public Function ExisteCapa( _
                ByVal NombreCapa As String) As Boolean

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
' CREAR CAPA SI NO EXISTE
' =========================================================
Public Sub CrearCapaSiNoExiste( _
                ByVal NombreCapa As String)

    If Trim(NombreCapa) = "" Then Exit Sub

    If Not ExisteCapa(NombreCapa) Then
        acadDoc.Layers.Add NombreCapa
    End If

End Sub

' =========================================================
' GROSOR
' =========================================================
Public Function ConvertirGrosorLineweight( _
                ByVal mm As Double) As Integer

    ConvertirGrosorLineweight = mm * 100

End Function

' =========================================================
' DIBUJAR LINEA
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

    ' =========================================
    ' CAPA
    ' =========================================

    If Trim(NombreCapa) <> "" Then
    
        CrearCapaSiNoExiste NombreCapa
        
        objLinea.Layer = NombreCapa
        
    End If

    ' =========================================
    ' LINETYPE
    ' =========================================

    If Not TiposCargados.Exists(UCase(TipoLinea)) Then

        On Error Resume Next
        
        acadDoc.Linetypes.Load TipoLinea, "acad.lin"
        
        TiposCargados.Add UCase(TipoLinea), True
        
        On Error GoTo 0

    End If

    objLinea.LineType = TipoLinea
    objLinea.LinetypeScale = EscalaTipoLinea

    ' =========================================
    ' GROSOR
    ' =========================================

    If Grosor > 0 Then
        objLinea.LineWeight = ConvertirGrosorLineweight(Grosor)
    End If

End Sub

' =========================================================
' CREAR POLILINEA
' =========================================================
Public Function CrearPolilineaCerrada( _
                ByVal coords As Variant) As Object

    Dim pline As Object

    Set pline = acadDoc.ModelSpace.AddLightWeightPolyline(coords)

    pline.Closed = True

    Set CrearPolilineaCerrada = pline

End Function

' =========================================================
' HATCH
' =========================================================
Public Sub HacerHatch( _
            ByVal Entidad As Object, _
            ByVal Patron As String, _
            Optional ByVal escala As Double = 1#)

    Dim hatchObj As Object
    Dim outerLoop(0 To 0) As Object

    Set hatchObj = acadDoc.ModelSpace.AddHatch( _
                        0, _
                        Patron, _
                        True)

    Set outerLoop(0) = Entidad

    hatchObj.AppendOuterLoop outerLoop

    hatchObj.PatternScale = escala

    hatchObj.Evaluate

End Sub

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

    pto(0) = x
    pto(1) = y
    pto(2) = 0

    Set objTexto = acadDoc.ModelSpace.AddText( _
                        texto, _
                        pto, _
                        Altura)

    ' =========================================
    ' CAPA
    ' =========================================

    If Trim(NombreCapa) <> "" Then
    
        CrearCapaSiNoExiste NombreCapa
        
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

        Case "L": TipoAlineacion = 0
        Case "C": TipoAlineacion = 1
        Case "R": TipoAlineacion = 2
        Case "A": TipoAlineacion = 3
        Case "M": TipoAlineacion = 4
        Case "F": TipoAlineacion = 5

        Case "TL": TipoAlineacion = 6
        Case "TC": TipoAlineacion = 7
        Case "TR": TipoAlineacion = 8

        Case "ML": TipoAlineacion = 9
        Case "MC": TipoAlineacion = 10
        Case "MR": TipoAlineacion = 11

        Case "BL": TipoAlineacion = 12
        Case "BC": TipoAlineacion = 13
        Case "BR": TipoAlineacion = 14

        Case Else
            TipoAlineacion = 0

    End Select

    objTexto.Alignment = TipoAlineacion

    objTexto.TextAlignmentPoint = pto

End Sub

' =========================================================
' FORMATO PROFUNDIDAD
' =========================================================
Public Function FormPro( _
                ByVal valor As Integer) As String

    Dim entero As Integer
    Dim decimalPart As Integer

    entero = valor \ 10

    decimalPart = (valor Mod 10) * 10

    FormPro = CStr(entero) & "." & _
              Format(decimalPart, "00")

End Function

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

    Datos(0) = x1
    Datos(1) = y1

    Datos(2) = x2
    Datos(3) = y2

    Datos(4) = x3
    Datos(5) = y3

    Datos(6) = x4
    Datos(7) = y4

    Set pl = CrearPolilineaCerrada(Datos)

    If Trim(NombreCapa) <> "" Then
    
        CrearCapaSiNoExiste NombreCapa
        
        pl.Layer = NombreCapa
        
    End If

    HacerHatch pl, Patron, escala

End Sub

' =========================================================
' OBTENER RANGO PROFUNDIDAD
' =========================================================
Public Function ObtenerRangoProfundidad( _
                ByVal Celda As Range) As Variant

    Dim resultados(0 To 3) As Double

    Dim partes() As String

    Dim TextoActual As String
    Dim TextoAnterior As String

    resultados(0) = 0
    resultados(1) = 0
    resultados(2) = 0
    resultados(3) = 0

    ' =========================================
    ' ACTUAL
    ' =========================================

    TextoActual = Trim(CStr(Celda.Text))

    If InStr(TextoActual, "-") > 0 Then

        partes = Split(TextoActual, "-")

        If UBound(partes) >= 1 Then
        
            resultados(2) = val( _
                    Replace(Trim(partes(0)), ",", "."))
                    
            resultados(3) = val( _
                    Replace(Trim(partes(1)), ",", "."))
                    
        End If

    End If

    ' =========================================
    ' ANTERIOR
    ' =========================================

    If Celda.Row > 1 Then

        TextoAnterior = Trim(CStr( _
                        Celda.OFFSET(-1, 0).Text))

        If InStr(TextoAnterior, "-") > 0 Then

            partes = Split(TextoAnterior, "-")

            If UBound(partes) >= 1 Then
            
                resultados(0) = val( _
                        Replace(Trim(partes(0)), ",", "."))
                        
                resultados(1) = val( _
                        Replace(Trim(partes(1)), ",", "."))
                        
            End If

        End If

    End If

    ObtenerRangoProfundidad = resultados

End Function

