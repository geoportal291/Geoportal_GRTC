VERSION 5.00
Begin {C62A69F0-16DC-11CE-9E98-00AA00574A4F} Perfiles 
   Caption         =   "Generador de Perfiles"
   ClientHeight    =   5625
   ClientLeft      =   120
   ClientTop       =   468
   ClientWidth     =   6708
   OleObjectBlob   =   "Perfiles.frx":0000
   StartUpPosition =   1  'Centrar en propietario
End
Attribute VB_Name = "Perfiles"
Attribute VB_GlobalNameSpace = False
Attribute VB_Creatable = False
Attribute VB_PredeclaredId = True
Attribute VB_Exposed = False
Private Sub BTNFull_Click()
Dim ws As Worksheet
    Dim fila As Long
    Dim valorActual As Variant
    Dim valorAnterior As Variant
    Dim totalCalicatas As Long
    Dim respuesta As VbMsgBoxResult

    Set ws = Worksheets("Resumen")

    fila = 10
    totalCalicatas = 0
    valorAnterior = ""

    Do While True

        valorActual = ws.Cells(fila, "C").Value

        '====================================
        ' BREAK REAL (VACÍO)
        '====================================
        If Trim(valorActual) = "" Then Exit Do

        '====================================
        ' SOLO CONTAR SI CAMBIA EL VALOR
        '====================================
        If valorActual <> valorAnterior Then
            totalCalicatas = totalCalicatas + 1
            valorAnterior = valorActual
        End If

        fila = fila + 1

    Loop

    '====================================
    ' VALIDACIÓN
    '====================================
    If totalCalicatas = 0 Then
        MsgBox "No existen calicatas para imprimir.", vbExclamation
        Exit Sub
    End If

    '====================================
    ' WARNING
    '====================================
    respuesta = MsgBox( _
        "? ATENCIÓN" & vbCrLf & vbCrLf & _
        "Se imprimirán TODAS las calicatas únicas." & vbCrLf & _
        "Total detectado: " & totalCalicatas & vbCrLf & vbCrLf & _
        "¿Desea continuar?", _
        vbYesNo + vbExclamation, _
        "Confirmación de impresión")

    If respuesta = vbNo Then Exit Sub

    '====================================
    ' EJECUCIÓN
    '====================================
    Call GenerarFichas
End Sub

Private Sub BTNPuntual_Click()
    Call cPerfil_Unico
End Sub


Private Sub CommandButton1_Click()
    Set ws = Worksheets("Registro")
    Call LimpiarTODO(ws)
End Sub

Private Sub LBox_DblClick(ByVal Cancel As MSForms.ReturnBoolean)

    Dim calicata As String
    Dim cod As String


    If LBox.ListIndex = -1 Then Exit Sub

    'Columna 3 (índice 2)
    calicata = LBox.List(LBox.ListIndex, 2)
    cod = LBox.List(LBox.ListIndex, 0)

    MsgBox "Calicata seleccionada: " & calicata

    Call ImprimirCalicataUnica(calicata, cod)
End Sub


