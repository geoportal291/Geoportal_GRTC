Attribute VB_Name = "Módulo6"
Sub MostrarPERFIL()
    Perfiles.Show vbModeless
    CargarProg
End Sub
Public Sub cPerfil_Unico()

    Dim i As Long

    Dim codigo As String
    Dim TextoCalicata As String
    Dim NroCalicata As Long

    Dim lb As MSForms.ListBox

    Dim haySeleccion As Boolean

    Set lb = Perfiles.LBox

    haySeleccion = False

    If lb.ListCount = 0 Then

        MsgBox "La lista está vacía.", vbExclamation
        Exit Sub

    End If

    For i = 0 To lb.ListCount - 1

        If lb.Selected(i) Then

            haySeleccion = True

            codigo = Trim$(CStr(lb.List(i, 0)))

            TextoCalicata = Trim$(CStr(lb.List(i, 2)))

            TextoCalicata = Replace(TextoCalicata, "C-", "", , , vbTextCompare)
            TextoCalicata = Replace(TextoCalicata, "C", "", , , vbTextCompare)
            TextoCalicata = Trim$(TextoCalicata)

            '==================================================
            ' DEBUG LISTBOX
            '==================================================
            'MsgBox _
                "FILA LISTBOX : " & i & vbCrLf & vbCrLf & _
                "CODIGO      : " & lb.List(i, 0) & vbCrLf & _
                "PROGRESIVA  : " & lb.List(i, 1) & vbCrLf & _
                "CALICATA    : " & lb.List(i, 2) & vbCrLf & _
                "LADO        : " & lb.List(i, 3) & vbCrLf & _
                "ESTRATO     : " & lb.List(i, 4), _
                vbInformation, _
                "DEBUG LISTBOX"

            If Len(TextoCalicata) = 0 Then

                'MsgBox _
                    "Calicata vacía en la fila " & (i + 1), _
                    vbExclamation

                GoTo SiguienteItem

            End If

            If Not IsNumeric(TextoCalicata) Then

                'MsgBox _
                    "Calicata inválida: " & TextoCalicata, _
                    vbExclamation

                GoTo SiguienteItem

            End If

            NroCalicata = CLng(val(TextoCalicata))

            '==================================================
            ' DEBUG EXPORTACION
            '==================================================
            'MsgBox _
                "ANTES DE EXPORTAR" & vbCrLf & vbCrLf & _
                "CODIGO    : " & codigo & vbCrLf & _
                "CALICATA  : " & NroCalicata, _
                vbInformation, _
                "DEBUG EXPORTAR"

            Debug.Print _
                "Fila=" & i & _
                " Codigo=" & codigo & _
                " Calicata=" & NroCalicata

            
            Call ExportarITERATIVO( _
                    codigo, _
                    NroCalicata)

        End If

SiguienteItem:

    Next i

    If Not haySeleccion Then

        MsgBox _
            "No se ha seleccionado ningún ítem.", _
            vbExclamation

    End If

End Sub

Private Sub CargarProg()
    Dim ws As Worksheet
    Dim ultimaFila As Long
    Dim data As Variant
    Dim arr() As Variant
    Dim i As Long
    Dim km As Long, m As Long
    Dim totalFilas As Long
    
    '--- Optimización de rendimiento
    Application.ScreenUpdating = False
    Application.EnableEvents = False
    Application.Calculation = xlCalculationManual
    
    '--- Definir hoja (ajusta el nombre si es distinto)
    Set ws = ThisWorkbook.Sheets("BD_PR_PE")
    
    '--- Determinar última fila con datos
    ultimaFila = ws.Cells(ws.Rows.Count, "A").End(xlUp).Row
    If ultimaFila < 3 Then GoTo Salida
    
    '--- Leer todo el rango a memoria (A:AA)
    ' Columna: A=CODIGO(1), D=progresiva(4), F=lado(6), G=descripcion(7), L=estrato(12)
    ' Nota: Si tu rango inicia en A2, el primer elemento del array data(1, x) es la Fila 2
    data = ws.Range("A2:AA" & ultimaFila).Value2
    totalFilas = UBound(data, 1)
    
    '--- Crear array destino (5 columnas, ya lo tenías así)
    ReDim arr(1 To totalFilas, 1 To 5)
    
    For i = 1 To totalFilas
        ' Columna 1 del ListBox: CODIGO (Columna A - Índice 1)
        arr(i, 1) = data(i, 1)
        
        ' Columna 2 del ListBox: PROGRESIVA (Columna D - Índice 4, en formato "KM x+xxx")
        If IsNumeric(data(i, 4)) And data(i, 4) <> "" Then
            km = Int(data(i, 4) / 1000)
            m = data(i, 4) Mod 1000
            arr(i, 2) = "KM " & km & "+" & Format(m, "000")
        Else
            arr(i, 2) = ""
        End If
        
        ' Columna 3 del ListBox: DESCRIPCIÓN (Columna G - Índice 7)
        ' Se mueve el índice 7 a la columna 3 del array
        arr(i, 3) = data(i, 7)
            
        ' Columna 4 del ListBox: LADO (Columna F - Índice 6)
        ' Se mueve el índice 6 a la columna 4 del array
        arr(i, 4) = data(i, 6)
        
        ' Columna 5 del ListBox: ESTRATO (Columna L - Índice 12)
        ' Se mueve el índice 12 a la columna 5 del array
        arr(i, 5) = data(i, 12)
        
    Next i
    
    '--- Cargar datos al ListBox (Ajuste a 5 columnas)
    With Perfiles.LBox
        .Clear
        .ColumnCount = 5 ' ¡Corregido a 5!
        .ColumnWidths = "80;60;40;25;25" ' Ajustado para 5 columnas (CODIGO; PROGRESIVA; DESCRIPCIÓN; LADO; ESTRATO)
        .List = arr
    End With

Salida:
    '--- Restaurar configuración
    Application.ScreenUpdating = True
    Application.EnableEvents = True
    Application.Calculation = xlCalculationAutomatic
End Sub
