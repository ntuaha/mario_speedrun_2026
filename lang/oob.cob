       IDENTIFICATION DIVISION.
       PROGRAM-ID. OOB.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 MEM.
          05 SLOT PIC 99 OCCURS 4 TIMES.
          05 STEP-NO PIC 99 VALUE 1.
       01 I PIC 99.
       01 N PIC 99.
       01 ARG PIC X(2).
       PROCEDURE DIVISION.
           ACCEPT ARG FROM COMMAND-LINE.
           MOVE FUNCTION NUMVAL(ARG) TO N.
           PERFORM VARYING I FROM 1 BY 1 UNTIL I > N
               MOVE 99 TO SLOT(I)
           END-PERFORM.
           DISPLAY "wrote " N " items; step = " STEP-NO.
           STOP RUN.
