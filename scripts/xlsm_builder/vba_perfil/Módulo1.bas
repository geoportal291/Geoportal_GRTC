Attribute VB_Name = "Módulo1"
Public acadApp As Object
Public acadDoc As Object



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
    
End Sub

Private Sub btnDibujar_Click()

    Call ConectarAutoCAD
    
    Dim pt As Variant
    
    pt = acadDoc.Utility.GetPoint(, "Seleccione punto de inserción: ")
    
    Call CrearBaseSenal(CDbl(pt(0)), CDbl(pt(1)))

End Sub

Public Sub DibujarLinea( _
            ByVal x1 As Double, _
            ByVal y1 As Double, _
            ByVal x2 As Double, _
            ByVal y2 As Double, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal TipoLinea As String = "Continuous", _
            Optional ByVal Grosor As Double = 0#, _
            Optional ByVal EscalaTipoLinea As Double = 1#)

    Dim P1(0 To 2) As Double
    Dim P2(0 To 2) As Double
    
    Dim objLinea As Object
    
    ' =========================================
    ' PUNTOS
    ' =========================================
    
    P1(0) = x1
    P1(1) = y1
    P1(2) = 0
    
    P2(0) = x2
    P2(1) = y2
    P2(2) = 0
    
    ' =========================================
    ' CREAR LINEA
    ' =========================================
    
    Set objLinea = acadDoc.ModelSpace.AddLine(P1, P2)
    
    ' =========================================
    ' CAPA
    ' =========================================
    
    If Trim(NombreCapa) <> "" Then
    
        If Not ExisteCapa(NombreCapa) Then
            acadDoc.Layers.Add NombreCapa
        End If
        
        objLinea.Layer = NombreCapa
        
    End If
    
    ' =========================================
    ' TIPO DE LINEA
    ' =========================================
    
    On Error Resume Next
    
    acadDoc.Linetypes.Load TipoLinea, "acad.lin"
    
    objLinea.LineType = TipoLinea
    
    On Error GoTo 0
    
    ' =========================================
    ' ESCALA TIPO LINEA
    ' =========================================
    
    objLinea.LinetypeScale = EscalaTipoLinea
    
    ' =========================================
    ' GROSOR
    ' =========================================
    
    If Grosor > 0 Then
        objLinea.LineWeight = ConvertirGrosorLineweight(Grosor)
    End If
    
    ' =========================================
    ' ACTUALIZAR
    ' =========================================
    
    objLinea.Update

End Sub

Public Function CrearPolilineaCerrada(coords As Variant) As Object

    Dim pline As Object
    
    Set pline = acadDoc.ModelSpace.AddLightWeightPolyline(coords)
    
    pline.Closed = True
    pline.Update
    
    Set CrearPolilineaCerrada = pline

End Function

Public Sub HacerHatch(Entidad As Object, Patron As String, escala As Double)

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
    
    acadDoc.Regen acAllViewports

End Sub

Public Sub CrearBaseSenal(px As Double, py As Double)

    Dim xIzq As Double
    Dim xDer As Double
    
    Dim ySup As Double
    Dim yInf As Double
    
    xIzq = px
    xDer = px + 664
    
    ySup = py
    yInf = py - 220

    ' =========================================
    ' LINEAS VERTICALES
    ' =========================================
    
    ' Vertical izquierda
    Call DibujarLinea(xIzq, ySup, xIzq, yInf)
    
    ' Vertical central
    Call DibujarLinea(xIzq + 40, ySup, xIzq + 40, yInf)
    
    ' Vertical borde interno
    Call DibujarLinea(xIzq + 64, ySup, xIzq + 64, yInf)
    
    ' Vertical derecha
    Call DibujarLinea(xDer, ySup, xDer, yInf)

    ' =========================================
    ' LINEAS HORIZONTALES
    ' =========================================
    
    ' Horizontal superior
    Call DibujarLinea(xIzq, ySup, xDer, ySup)
    
    ' Horizontal inferior
    Call DibujarLinea(xIzq, yInf, xDer, yInf)


    ' =========================================
    ' LINEAS HORIZONTALES INTERNAS
    ' =========================================
    Dim xxIzq As Double
    Dim xxDer As Double
    Dim yySup As Double
    Dim yyInf As Double
        
    
      xxIzq = px + 64
      xxDer = px + 664
      
      yySup = py - 5
      yyInf = py - 212
    
      ' Horizontal superior
    Call DibujarLinea(xxIzq, yySup, xxDer, yySup)
    Call DibujarLinea(xxIzq, yyInf, xxDer, yyInf)
    
    ' =========================================
    ' LINEAS VERTICALES INTERNAS
    ' =========================================
    For i = 1 To 19
      Call DibujarLinea(xxIzq + i * 30, yySup, xxIzq + i * 30, yySup - 207)
    Next i
    
    ' =========================================
    ' LINEAS VERTICALES INTERNAS REGLA
    ' =========================================
    
    For i = 1 To 2
      Call DibujarLinea(xxIzq - i * 3, yySup, xxIzq - i * 3, yySup - 200)
    Next i
    
    For i = 0 To 20

    ' Línea principal
    
    Call DibujarLinea( _
            xxIzq - 0, _
            yySup - i * 10, _
            xxIzq - 6, _
            yySup - i * 10, _
            "BORDE", _
            "Continuous", _
            0.3)

    ' Línea interlineada
    
    Call DibujarLinea( _
            xxIzq - 6, _
            yySup - i * 10, _
            xxIzq - 15, _
            yySup - i * 10, _
            "BORDE", _
            "DASHED2", _
            0.3, _
            5)

    Next i
    
    ' =========================================
    ' TEXTO
    ' =========================================
   For i = 0 To 20
      Call CrearTexto(FormPro(i), xxIzq - 21.5, yySup - i * 10, 3, "TEXTOS", "Standard")
   Next i
   
   Call CrHatch(xxIzq, yySup)
End Sub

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

Public Function ConvertirGrosorLineweight(ByVal mm As Double) As Integer

    Select Case mm
    
        Case 0
            ConvertirGrosorLineweight = -3
        
        Case 0.05
            ConvertirGrosorLineweight = 5
        
        Case 0.09
            ConvertirGrosorLineweight = 9
        
        Case 0.13
            ConvertirGrosorLineweight = 13
        
        Case 0.15
            ConvertirGrosorLineweight = 15
        
        Case 0.18
            ConvertirGrosorLineweight = 18
        
        Case 0.2
            ConvertirGrosorLineweight = 20
        
        Case 0.25
            ConvertirGrosorLineweight = 25
        
        Case 0.3
            ConvertirGrosorLineweight = 30
        
        Case 0.35
            ConvertirGrosorLineweight = 35
        
        Case 0.4
            ConvertirGrosorLineweight = 40
        
        Case 0.5
            ConvertirGrosorLineweight = 50
        
        Case 0.53
            ConvertirGrosorLineweight = 53
        
        Case 0.6
            ConvertirGrosorLineweight = 60
        
        Case 0.7
            ConvertirGrosorLineweight = 70
        
        Case 0.8
            ConvertirGrosorLineweight = 80
        
        Case 0.9
            ConvertirGrosorLineweight = 90
        
        Case 1#
            ConvertirGrosorLineweight = 100
        
        Case 1.06
            ConvertirGrosorLineweight = 106
        
        Case 1.2
            ConvertirGrosorLineweight = 120
        
        Case 1.4
            ConvertirGrosorLineweight = 140
        
        Case 1.58
            ConvertirGrosorLineweight = 158
        
        Case 2#
            ConvertirGrosorLineweight = 200
        
        Case Else
            ConvertirGrosorLineweight = -3
    
    End Select

End Function

Public Sub CrearTexto( _
            ByVal texto As String, _
            ByVal x As Double, _
            ByVal y As Double, _
            Optional ByVal Altura As Double = 2.5, _
            Optional ByVal NombreCapa As String = "", _
            Optional ByVal NombreEstilo As String = "STANDARD", _
            Optional ByVal Rotacion As Double = 0#)

    Dim pto(0 To 2) As Double
    
    Dim objTexto As Object
    
    ' =========================================
    ' PUNTO INSERCION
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
    
    If NombreCapa <> "" Then
    
        If Not ExisteCapa(NombreCapa) Then
            acadDoc.Layers.Add NombreCapa
        End If
        
        objTexto.Layer = NombreCapa
        
    End If
    
    ' =========================================
    ' ESTILO DE TEXTO
    ' =========================================
    
    If Not ExisteEstiloTexto(NombreEstilo) Then
        CrearEstiloTexto NombreEstilo
    End If
    
    objTexto.StyleName = NombreEstilo
    
    ' =========================================
    ' ROTACION
    ' =========================================
    
    objTexto.Rotation = Rotacion * 3.14159265358979 / 180#
    
    objTexto.Update

End Sub

Public Function ExisteEstiloTexto(ByVal NombreEstilo As String) As Boolean

    Dim Estilo As Object
    
    ExisteEstiloTexto = False
    
    For Each Estilo In acadDoc.TextStyles
    
        If UCase(Estilo.Name) = UCase(NombreEstilo) Then
            ExisteEstiloTexto = True
            Exit Function
        End If
        
    Next Estilo

End Function

Public Sub CrearEstiloTexto(ByVal NombreEstilo As String)

    Dim nuevoEstilo As Object
    
    Set nuevoEstilo = acadDoc.TextStyles.Add(NombreEstilo)
    
    ' =========================================
    ' FUENTE
    ' =========================================
    
    nuevoEstilo.fontFile = "Arial.ttf"
    
    ' =========================================
    ' ALTURA = 0
    ' PERMITE CONTROLAR POR OBJETO
    ' =========================================
    
    nuevoEstilo.Height = 0
    
    nuevoEstilo.Width = 1
    
    nuevoEstilo.ObliqueAngle = 0
    
    nuevoEstilo.Update

End Sub

Public Function FormPro(ByVal valor As Integer) As String

    Dim entero As Integer
    Dim decimalPart As Integer
    
    entero = valor \ 10
    decimalPart = (valor Mod 10) * 10
    
    FormPro = CStr(entero) & "." & Format(decimalPart, "00")

End Function


Public Sub CrHatch(ByVal px As Double, ByVal py As Double)

    Dim i As Integer
    
    Dim y1 As Double
    Dim y2 As Double
    
    Dim Datos(0 To 7) As Double
    
    Dim pl As Object

    For i = 0 To 19

        ' =========================================
        ' COORDENADAS VERTICALES
        ' =========================================
        
        y1 = i * 10
        y2 = y1 + 10
        
        ' =========================================
        ' PRIMERA ITERACION
        '
        ' (0,-6)
        ' (0,-3)
        ' (10,-3)
        ' (10,-6)
        '
        ' SEGUNDA ITERACION
        '
        ' (10,0)
        ' (10,-3)
        ' (20,-3)
        ' (20,0)
        '
        ' EN SENTIDO VERTICAL
        ' =========================================
        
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
        
        ' =========================================
        ' CREAR POLILINEA
        ' =========================================
        
        Set pl = CrearPolilineaCerrada(Datos)
        
        ' =========================================
        ' HATCH
        ' =========================================
        
        Call HacerHatch(pl, "SOLID", 1)

    Next i

End Sub
