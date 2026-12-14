Attribute VB_Name = "Módulo9"
Option Explicit

Public Sub EvaluarArchivosRoca()

    Dim wsDatos As Worksheet
    Dim wsOut As Worksheet
    Dim UltFila As Long
    Dim Datos As Variant

    Dim Dic As Object
    Set Dic = CreateObject("Scripting.Dictionary")

    Dim RutaBase As String
    Dim RutaXLS As String
    Dim RutaPDF As String

    RutaBase = ThisWorkbook.Path
    RutaXLS = RutaBase & "\xls\"
    RutaPDF = RutaBase & "\pdf\"

    Set wsDatos = ThisWorkbook.Worksheets("Resumen")

    UltFila = wsDatos.Cells(wsDatos.Rows.Count, "C").End(xlUp).Row

    Datos = wsDatos.Range("A10:W" & UltFila).Value2

    Dim i As Long
    Dim Cal As Long
    Dim Est As Long
    Dim Clave As String

    '=========================
    ' Crear índice en memoria
    '=========================

    For i = 1 To UBound(Datos)

        If IsNumeric(Datos(i, 3)) And IsNumeric(Datos(i, 5)) Then

            Cal = CLng(Datos(i, 3))
            Est = CLng(Datos(i, 5))

            Clave = Cal & "|" & Est

            Dic(Clave) = Datos(i, 23)        'Columna W

        End If

    Next i

    '=========================
    'Crear hoja evaluación
    '=========================

    On Error Resume Next
    Application.DisplayAlerts = False
    Worksheets("EVALUACION").Delete
    Application.DisplayAlerts = True
    On Error GoTo 0

    Set wsOut = Worksheets.Add

    wsOut.Name = "EVALUACION"

    wsOut.Range("A1:G1") = Array( _
    "Nombre Archivo", _
    "Ubicación XLS", _
    "Ubicación PDF", _
    "Calicata", _
    "Estrato", _
    "Columna W", _
    "¿Contiene ROCA?")

    '=========================
    'Recorrer archivos
    '=========================
    Dim ContRoca As Long

    Dim Archivo As String

    Dim PosC As Long
    Dim PosE As Long

    Dim TxtCal As String
    Dim TxtEst As String

    Dim Descripcion As String

    Dim FilaOut As Long

    FilaOut = 2

    Archivo = Dir(RutaXLS & "*.xls*")

    Do While Archivo <> ""

        PosC = InStr(1, Archivo, "C - ", vbTextCompare)

        PosE = InStr(1, Archivo, "E=", vbTextCompare)

        If PosC > 0 And PosE > 0 Then

            TxtCal = Mid(Archivo, PosC + 4)

            TxtCal = Split(TxtCal, "¦")(0)
            TxtCal = Trim(TxtCal)

            TxtEst = Mid(Archivo, PosE + 2)

            TxtEst = Split(TxtEst, ".")(0)
            TxtEst = Trim(TxtEst)

            If IsNumeric(TxtCal) And IsNumeric(TxtEst) Then

                Cal = CLng(TxtCal)
                Est = CLng(TxtEst)

                Clave = Cal & "|" & Est

                If Dic.Exists(Clave) Then

                    Descripcion = Dic(Clave)

                Else

                    Descripcion = "NO ENCONTRADO"

                End If

                wsOut.Cells(FilaOut, 1) = Archivo
                wsOut.Cells(FilaOut, 2) = RutaXLS & Archivo
                Dim NombrePDF As String

                NombrePDF = Left$(Archivo, InStrRev(Archivo, ".") - 1) & ".pdf"
                
                wsOut.Cells(FilaOut, 3) = RutaPDF & NombrePDF
                wsOut.Cells(FilaOut, 4) = Cal
                wsOut.Cells(FilaOut, 5) = Est
                wsOut.Cells(FilaOut, 6) = Descripcion

                If InStr(1, UCase$(Descripcion), "ROCA") > 0 _
                Or InStr(1, UCase$(Descripcion), "ENROCADO") > 0 Then
                
                    wsOut.Cells(FilaOut, 7).Value = "SI"
                    ContRoca = ContRoca + 1
                
                Else
                
                    wsOut.Cells(FilaOut, 7).Value = "NO"
                
                End If

                FilaOut = FilaOut + 1

            End If

        End If

        Archivo = Dir

    Loop

    wsOut.Columns.AutoFit
    ' /////////////////////////////////////////////////////////
    'LLAMAMOS LA CODIGO DE PURGA
    ' /////////////////////////////////////////////////////////
    If ContRoca > 0 Then

        If MsgBox(ContRoca & _
                  " archivos fueron identificados como ROCA." & vbCrLf & vbCrLf & _
                  "¿Desea mover los archivos a la carpeta Purgados?", _
                  vbQuestion + vbYesNo, _
                  "Purga de archivos") = vbYes Then
    
            MoverArchivosRoca
    
        End If

    Else
    
        MsgBox "No se encontraron archivos para purgar.", vbInformation
    
    End If

    MsgBox "Proceso terminado." & vbCrLf & _
           "Archivos evaluados: " & FilaOut - 2, vbInformation

End Sub

Public Sub MoverArchivosRoca()

    Dim ws As Worksheet
    Dim UltFila As Long
    Dim i As Long

    Dim RutaBase As String

    Dim CarpetaPurgados As String
    Dim CarpetaXLS As String
    Dim CarpetaPDF As String

    Set ws = ThisWorkbook.Worksheets("EVALUACION")

    RutaBase = ThisWorkbook.Path

    CarpetaPurgados = RutaBase & "\Purgados"
    CarpetaXLS = CarpetaPurgados & "\xls"
    CarpetaPDF = CarpetaPurgados & "\pdf"

    CrearCarpeta CarpetaPurgados
    CrearCarpeta CarpetaXLS
    CrearCarpeta CarpetaPDF

    UltFila = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row

    Application.ScreenUpdating = False

    For i = 2 To UltFila

        If UCase$(Trim$(ws.Cells(i, 7).Value)) = "SI" Then

            MoverArchivo ws.Cells(i, 2).Value, CarpetaXLS
            MoverArchivo ws.Cells(i, 3).Value, CarpetaPDF

        End If

    Next i

    Application.ScreenUpdating = True

    MsgBox "Los archivos fueron movidos correctamente a la carpeta Purgados.", vbInformation

End Sub

Private Sub MoverArchivo(ByVal RutaOrigen As String, _
                         ByVal CarpetaDestino As String)

    Dim Destino As String
    Dim NombreArchivo As String

    If Len(Dir$(RutaOrigen)) = 0 Then Exit Sub

    NombreArchivo = Mid$(RutaOrigen, InStrRev(RutaOrigen, "\") + 1)

    Destino = CarpetaDestino & "\" & NombreArchivo

    Destino = ObtenerNombreDisponible(Destino)

    Name RutaOrigen As Destino

End Sub

Private Sub CrearCarpeta(ByVal Ruta As String)

    If Len(Dir(Ruta, vbDirectory)) = 0 Then

        MkDir Ruta

    End If

End Sub

Private Function ObtenerNombreDisponible(ByVal Ruta As String) As String

    Dim Base As String
    Dim Extension As String
    Dim p As Long

    p = InStrRev(Ruta, ".")

    Base = Left$(Ruta, p - 1)
    Extension = Mid$(Ruta, p)

    ObtenerNombreDisponible = Ruta

    If Len(Dir(Ruta)) > 0 Then

        ObtenerNombreDisponible = Base & "_" & _
                                  Format(Now, "yyyymmdd_hhnnss") & _
                                  Extension

    End If

End Function

