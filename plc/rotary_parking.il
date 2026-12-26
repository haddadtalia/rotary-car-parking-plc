// ROTARY CAR PARKING - 5 platforms - Delta DVP-12SA2 - instruction list, 50 networks
//
// X0 gate open       X1 gate closed     X3 car at entrance   X4 CONFIRM
// X5 START           X6 STOP            X7 platform aligned  (all normally open)
// Y0 stepper pulses  Y1 direction       Y2 gate open         Y3 gate close
//
// D100 card from the PC (1-5)   D102 state   D110 card in progress   D120 steps left   D510 scratch
// D500 platform at the entrance, D501/D502 one/two steps clockwise, D504/D503 counter-clockwise (0 = free)
// D505 number of the platform at the entrance
// M2 paused  M10 aligning  M11 aligned once  M12 step running  M13 left the sensor  M20 operation running
// M21 turning  M22 opening  M23 car passing  M24 closing  M25 finishing  M30 counter-clockwise
// M40 car seen  M50 stepper fault  M60 retrieval  M64 ready  M70 choosing the target

// N1 Power-up: empty table, no command
LD M1002
ZRST D500 D505
MOV K0 D100
MOV K0 D110
MOV K0 D120

// N2 STOP pauses
LD X6
SET M2

// N3 START resumes and clears a stepper fault
LD X5
ANI X6
RST M2
RST M50

// N4 First START with the gate closed: align the loop
LD X5
ANI X6
AND X1
ANI M11
SET M10

// N5 Aligned: this platform is number 1
LD M10
AND X7
MOV K1 D505
SET M11
RST M10

// N6 Ready for a card
LD M11
ANI M20
ANI M70
ANI M2
ANI M50
AND X1
OUT M64

// N7 Reject card numbers above 5
LD> D100 K5
MOV K0 D100

// N8 Reject negative card numbers
LD< D100 K0
MOV K0 D100

// N9 Take the card
LD M64
AND> D100 K0
MOV D100 D110
MOV K0 D100
RST M60
SET M70

// N10 Retrieval: card is parked at the entrance
LD M70
AND= D500 D110
SET M60
MOV K0 D120
SET M20
SET M21
RST M70

// N11 Retrieval: card is parked 1 step clockwise
LD M70
AND= D501 D110
SET M60
MOV K1 D120
RST M30
SET M20
SET M21
RST M70

// N12 Retrieval: card is parked 2 steps clockwise
LD M70
AND= D502 D110
SET M60
MOV K2 D120
RST M30
SET M20
SET M21
RST M70

// N13 Retrieval: card is parked 2 steps counter-clockwise
LD M70
AND= D503 D110
SET M60
MOV K2 D120
SET M30
SET M20
SET M21
RST M70

// N14 Retrieval: card is parked 1 step counter-clockwise
LD M70
AND= D504 D110
SET M60
MOV K1 D120
SET M30
SET M20
SET M21
RST M70

// N15 New card but no car at the entrance: ignore
LD M70
ANI X3
MOV K0 D110
RST M70

// N16 Parking: free platform at the entrance
LD M70
AND= D500 K0
MOV K0 D120
SET M20
SET M21
RST M70

// N17 Parking: free platform 1 step clockwise
LD M70
AND= D501 K0
MOV K1 D120
RST M30
SET M20
SET M21
RST M70

// N18 Parking: free platform 1 step counter-clockwise
LD M70
AND= D504 K0
MOV K1 D120
SET M30
SET M20
SET M21
RST M70

// N19 Parking: free platform 2 steps clockwise
LD M70
AND= D502 K0
MOV K2 D120
RST M30
SET M20
SET M21
RST M70

// N20 Parking: free platform 2 steps counter-clockwise
LD M70
AND= D503 K0
MOV K2 D120
SET M30
SET M20
SET M21
RST M70

// N21 No free platform: ignore
LD M70
MOV K0 D110
RST M70

// N22 Direction (OFF = clockwise)
LD M30
AND M21
OUT Y1

// N23 Stepper pulses, only with the gate closed
LD M10
OR M12
AND X1
ANI M50
PLSY K800 K0 Y0

// N24 Platform has left the sensor for 0.2 s
LD M12
ANI X7
TMR T2 K2

// N25 Next X7 is a new platform
LD M12
AND T2
SET M13

// N26 Target platform reached: open the gate (motor already off)
LD M21
ANI M12
AND= D120 K0
ANI M2
RST M21
RST M40
SET M22

// N27 Clockwise step done: shift the table
LD M12
AND M13
AND X7
ANI M30
MOV D500 D510
MOV D501 D500
MOV D502 D501
MOV D503 D502
MOV D504 D503
MOV D510 D504
SUB D505 K1 D505
SUB D120 K1 D120
RST M12
RST M13

// N28 Counter-clockwise step done: shift the table
LD M12
AND M13
AND X7
AND M30
MOV D500 D510
MOV D504 D500
MOV D503 D504
MOV D502 D503
MOV D501 D502
MOV D510 D501
ADD D505 K1 D505
SUB D120 K1 D120
RST M12
RST M13

// N29 Platform number wraps 1 -> 5
LD M11
AND= D505 K0
MOV K5 D505

// N30 Platform number wraps 5 -> 1
LD M11
AND= D505 K6
MOV K1 D505

// N31 Start one step
LD M21
ANI M12
AND> D120 K0
ANI M2
ANI M50
AND X1
RST M13
SET M12

// N32 No platform within 5 s
LD M10
OR M12
ANI M50
TMR T3 K50

// N33 Stepper fault
LD T3
SET M50

// N34 Gate opening
LD M22
ANI X0
ANI M2
ANI Y3
OUT Y2

// N35 Gate open
LD M22
AND X0
RST M22
SET M23

// N36 Car seen in the gate
LD M23
AND X3
SET M40

// N37 Gate clear for 5 s after the car
LD M23
AND M40
ANI X3
ANI M2
TMR T4 K50

// N38 Start closing
LD M23
AND T4
RST M23
SET M24

// N39 Gate closing, stops if a car is seen
LD M24
ANI X1
ANI X3
ANI M2
ANI Y2
OUT Y3

// N40 Gate closed
LD M24
AND X1
RST M24
SET M25

// N41 Parking: CONFIRM saves the card
LD M25
ANI M60
AND X4
ANI M2
MOV D110 D500
MOV K0 D110
RST M25
RST M20

// N42 Retrieval: clear the platform
LD M25
AND M60
ANI M2
MOV K0 D500
MOV K0 D110
RST M25
RST M20

// N43 State 0: starting or paused
LD M1000
MOV K0 D102

// N44 State 1: ready
LD M64
MOV K1 D102

// N45 State 11: car waiting
LD M64
AND X3
MOV K11 D102

// N46 State 20: parking full
LD M64
AND> D500 K0
AND> D501 K0
AND> D502 K0
AND> D503 K0
AND> D504 K0
MOV K20 D102

// N47 State 10: loop turning
LD M10
OR M21
MOV K10 D102

// N48 State 12: gate cycle
LD M22
OR M23
OR M24
MOV K12 D102

// N49 State 15: waiting for CONFIRM
LD M25
ANI M60
MOV K15 D102

// N50 State 90: stepper fault
LD M50
MOV K90 D102

END
