Attribute VB_Name = "Módulo8"
Public Function SUCS( _
        RangoMallas As Range, _
        RangoPasantes As Range, _
        LL As Variant, _
        LP As Variant, _
        IP As Variant) As String

    Dim Mallas() As Variant
    Dim Pasantes() As Variant

    Dim i As Long
    Dim n As Long
    Dim TieneDatos As Boolean
    Dim Celda As Range

    '----------------------------------
    ' VALIDACIONES
    '----------------------------------
    If RangoMallas Is Nothing Then Exit Function
    If RangoPasantes Is Nothing Then Exit Function

    If Trim(CStr(LL)) = "" Then Exit Function
    If Trim(CStr(LP)) = "" Then Exit Function
    If Trim(CStr(IP)) = "" Then Exit Function

    ' Verificar que exista al menos un dato granulométrico
    For Each Celda In RangoPasantes.Cells

        If Trim(CStr(Celda.Value)) <> "" Then

            If IsNumeric(Celda.Value) Then
                TieneDatos = True
                Exit For
            End If

        End If

    Next Celda

    If Not TieneDatos Then Exit Function

    '----------------------------------
    ' CARGAR ARRAYS
    '----------------------------------
    n = RangoMallas.Columns.Count

    ReDim Mallas(0 To n - 1)
    ReDim Pasantes(0 To n - 1)

    For i = 1 To n

        Mallas(i - 1) = RangoMallas.Cells(1, i).Value
        Pasantes(i - 1) = RangoPasantes.Cells(1, i).Value

    Next i

    SUCS = ClasificarSUCS( _
                Mallas, _
                Pasantes, _
                CDbl(LL), _
                CDbl(LP), _
                CDbl(IP))

End Function

Public Function AASHTO( _
        RangoMallas As Range, _
        RangoPasantes As Range, _
        LL As Variant, _
        LP As Variant, _
        IP As Variant) As String

    Dim Mallas() As Variant
    Dim Pasantes() As Variant

    Dim i As Long
    Dim n As Long
    Dim TieneDatos As Boolean

    '----------------------------------
    ' VALIDACIONES
    '----------------------------------
    If RangoMallas Is Nothing Then Exit Function
    If RangoPasantes Is Nothing Then Exit Function

    If Trim(CStr(LL)) = "" Then Exit Function
    If Trim(CStr(LP)) = "" Then Exit Function
    If Trim(CStr(IP)) = "" Then Exit Function

    ' Verificar que exista al menos un dato granulométrico
    For Each Celda In RangoPasantes.Cells

        If Trim(CStr(Celda.Value)) <> "" Then

            If IsNumeric(Celda.Value) Then
                TieneDatos = True
                Exit For
            End If

        End If

    Next Celda

    If Not TieneDatos Then Exit Function

    '----------------------------------
    ' CARGAR ARRAYS
    '----------------------------------
    n = RangoMallas.Columns.Count

    ReDim Mallas(0 To n - 1)
    ReDim Pasantes(0 To n - 1)

    For i = 1 To n

        Mallas(i - 1) = RangoMallas.Cells(1, i).Value
        Pasantes(i - 1) = RangoPasantes.Cells(1, i).Value

    Next i

    AASHTO = ClasificarAASHTO(Mallas, Pasantes, _
                              CDbl(LL), _
                              CDbl(LP), _
                              CDbl(IP))

End Function


'=========================================================
' CLASIFICACIÓN SUCS ASTM D2487
'=========================================================
Public Function ClasificarSUCS( _
        ByVal Mallas As Variant, _
        ByVal Pasantes As Variant, _
        ByVal LL As Double, _
        ByVal LP As Double, _
        ByVal IP As Double) As String

    Dim P4 As Double
    Dim P200 As Double

    Dim Grava As Double
    Dim Arena As Double
    Dim Finos As Double

    Dim D10 As Double
    Dim D30 As Double
    Dim D60 As Double

    Dim Cu As Double
    Dim Cc As Double

    Dim ALine As Double

    Dim i As Long
    Dim EsGrava As Boolean
    Dim BienGradada As Boolean

    '------------------------------------
    ' BUSCAR N°4 Y N°200
    '------------------------------------
    For i = LBound(Mallas) To UBound(Mallas)

        Select Case NormalizarMalla(Mallas(i))

            Case "N4"
                P4 = CDbl(Pasantes(i))

            Case "N200"
                P200 = CDbl(Pasantes(i))

        End Select

    Next i

    Finos = P200
    Grava = 100 - P4
    Arena = P4 - P200

    EsGrava = (Grava > Arena)

    '------------------------------------
    ' LINEA A DE CASAGRANDE
    '------------------------------------
    ALine = 0.73 * (LL - 20)

    '------------------------------------
    ' D10 D30 D60
    '------------------------------------
    D10 = Dx(10, Mallas, Pasantes)
    D30 = Dx(30, Mallas, Pasantes)
    D60 = Dx(60, Mallas, Pasantes)

    If D10 > 0 And D30 > 0 And D60 > 0 Then

        Cu = D60 / D10

        Cc = (D30 * D30) / (D10 * D60)

    Else

        Cu = 0
        Cc = 0

    End If

    '=================================================
    ' SUELOS FINOS
    '=================================================
    If Finos >= 50 Then

        If LL < 50 Then

            If IP >= ALine Then
                ClasificarSUCS = "CL"
            Else
                ClasificarSUCS = "ML"
            End If

        Else

            If IP >= ALine Then
                ClasificarSUCS = "CH"
            Else
                ClasificarSUCS = "MH"
            End If

        End If

        Exit Function

    End If

    '=================================================
    ' SUELOS GRUESOS
    '=================================================
    If EsGrava Then

        BienGradada = (Cu >= 4 And Cc >= 1 And Cc <= 3)

        '---------------------------------
        ' MENOS DE 5% FINOS
        '---------------------------------
        If Finos < 5 Then

            If BienGradada Then
                ClasificarSUCS = "GW"
            Else
                ClasificarSUCS = "GP"
            End If

        '---------------------------------
        ' ENTRE 5% Y 12%
        '---------------------------------
        ElseIf Finos <= 12 Then

            If BienGradada Then

                If IP >= 7 And IP >= ALine Then
                    ClasificarSUCS = "GW-GC"
                Else
                    ClasificarSUCS = "GW-GM"
                End If

            Else

                If IP >= 7 And IP >= ALine Then
                    ClasificarSUCS = "GP-GC"
                Else
                    ClasificarSUCS = "GP-GM"
                End If

            End If

        '---------------------------------
        ' MÁS DE 12%
        '---------------------------------
        Else

            If IP >= 7 And IP >= ALine Then
                ClasificarSUCS = "GC"
            Else
                ClasificarSUCS = "GM"
            End If

        End If

    Else

        '=================================================
        ' ARENAS
        '=================================================
        BienGradada = (Cu >= 6 And Cc >= 1 And Cc <= 3)

        If Finos < 5 Then

            If BienGradada Then
                ClasificarSUCS = "SW"
            Else
                ClasificarSUCS = "SP"
            End If

        ElseIf Finos <= 12 Then

            If BienGradada Then

                If IP >= 7 And IP >= ALine Then
                    ClasificarSUCS = "SW-SC"
                Else
                    ClasificarSUCS = "SW-SM"
                End If

            Else

                If IP >= 7 And IP >= ALine Then
                    ClasificarSUCS = "SP-SC"
                Else
                    ClasificarSUCS = "SP-SM"
                End If

            End If

        Else

            If IP >= 7 And IP >= ALine Then
                ClasificarSUCS = "SC"
            Else
                ClasificarSUCS = "SM"
            End If

        End If

    End If

End Function

'=========================================================
' D10 D30 D60
'=========================================================
Private Function Dx( _
            ByVal Objetivo As Double, _
            ByVal Mallas As Variant, _
            ByVal Pasantes As Variant) As Double

    Dim i As Long

    Dim P1 As Double
    Dim P2 As Double

    Dim D1 As Double
    Dim D2 As Double

    For i = LBound(Pasantes) To UBound(Pasantes) - 1

        P1 = CDbl(Pasantes(i))
        P2 = CDbl(Pasantes(i + 1))

        If (P1 >= Objetivo And P2 <= Objetivo) Or _
           (P1 <= Objetivo And P2 >= Objetivo) Then

            D1 = AberturaMalla(Mallas(i))
            D2 = AberturaMalla(Mallas(i + 1))

            If D1 <= 0 Or D2 <= 0 Then Exit Function

            Dx = 10 ^ ( _
                    Log(D1) / Log(10) + _
                    (Objetivo - P1) * _
                    ((Log(D2) / Log(10)) - _
                     (Log(D1) / Log(10))) / _
                    (P2 - P1))

            Exit Function

        End If

    Next i

End Function

'=========================================================
' ABERTURA ASTM (mm)
'=========================================================
Private Function AberturaMalla(ByVal Nombre As String) As Double

    Select Case NormalizarMalla(Nombre)

        Case "3"
            AberturaMalla = 76.2

        Case "2"
            AberturaMalla = 50.8

        Case "1.5"
            AberturaMalla = 38.1

        Case "1"
            AberturaMalla = 25.4

        Case "0.75"
            AberturaMalla = 19

        Case "0.5"
            AberturaMalla = 12.7

        Case "0.375"
            AberturaMalla = 9.5

        Case "N4"
            AberturaMalla = 4.75

        Case "N10"
            AberturaMalla = 2

        Case "N20"
            AberturaMalla = 0.85

        Case "N40"
            AberturaMalla = 0.425

        Case "N60"
            AberturaMalla = 0.25

        Case "N140"
            AberturaMalla = 0.106

        Case "N200"
            AberturaMalla = 0.075

        Case Else
            AberturaMalla = 0

    End Select

End Function

'=========================================================
' NORMALIZACIÓN DE MALLAS
'=========================================================
Private Function NormalizarMalla(ByVal Txt As String) As String

    Txt = UCase(Trim(Txt))

    Txt = Replace(Txt, "NO. ", "N")
    Txt = Replace(Txt, "N° ", "N")
    Txt = Replace(Txt, "#", "N")

    Select Case Txt

        Case "3"""
            NormalizarMalla = "3"

        Case "2"""
            NormalizarMalla = "2"

        Case "1-1/2"""
            NormalizarMalla = "1.5"

        Case "1"""
            NormalizarMalla = "1"

        Case "3/4"""
            NormalizarMalla = "0.75"

        Case "1/2"""
            NormalizarMalla = "0.5"

        Case "3/8"""
            NormalizarMalla = "0.375"

        Case Else
            NormalizarMalla = Replace(Txt, " ", "")

    End Select

End Function


Public Function ClasificarAASHTO( _
        ByVal Mallas As Variant, _
        ByVal Pasantes As Variant, _
        ByVal LL As Double, _
        ByVal LP As Double, _
        ByVal IP As Double) As String

    Dim P10 As Double
    Dim P40 As Double
    Dim P200 As Double

    Dim GI As Long
    Dim Grupo As String

    Dim i As Long

    For i = LBound(Mallas) To UBound(Mallas)

        Select Case NormalizarMalla(Mallas(i))

            Case "N10"
                P10 = CDbl(Pasantes(i))

            Case "N40"
                P40 = CDbl(Pasantes(i))

            Case "N200"
                P200 = CDbl(Pasantes(i))

        End Select

    Next i

    '====================================
    ' MATERIALES GRANULARES
    '====================================
    If P200 <= 35 Then

        If P10 <= 50 And _
           P40 <= 30 And _
           P200 <= 15 And _
           IP <= 6 Then

            Grupo = "A-1-a"

        ElseIf P10 > 50 And _
               P40 <= 50 And _
               P200 <= 25 And _
               IP <= 6 Then

            Grupo = "A-1-b"

        ElseIf P40 > 50 And _
               P200 <= 10 And _
               IP <= 6 Then

            Grupo = "A-3"

        Else

            If LL <= 40 Then

                If IP <= 10 Then
                    Grupo = "A-2-4"
                Else
                    Grupo = "A-2-6"
                End If

            Else

                If IP <= 10 Then
                    Grupo = "A-2-5"
                Else
                    Grupo = "A-2-7"
                End If

            End If

        End If

    Else

        '====================================
        ' SUELOS FINOS
        '====================================

        If LL <= 40 Then

            If IP <= 10 Then
                Grupo = "A-4"
            Else
                Grupo = "A-6"
            End If

        Else

            If IP <= 10 Then

                Grupo = "A-5"

            Else

                If IP <= (LL - 30) Then
                    Grupo = "A-7-5"
                Else
                    Grupo = "A-7-6"
                End If

            End If

        End If

    End If

    GI = CalcularGI(P200, LL, IP)

    ClasificarAASHTO = Grupo & " (" & GI & ")"

End Function

Private Function CalcularGI( _
            ByVal F As Double, _
            ByVal LL As Double, _
            ByVal IP As Double) As Long

    Dim T1 As Double
    Dim T2 As Double
    Dim GI As Double

    T1 = (F - 35) * (0.2 + 0.005 * (LL - 40))
    T2 = 0.01 * (F - 15) * (IP - 10)

    If T1 < 0 Then T1 = 0
    If T2 < 0 Then T2 = 0

    GI = T1 + T2

    If GI < 0 Then GI = 0

    CalcularGI = Round(GI, 0)

End Function

