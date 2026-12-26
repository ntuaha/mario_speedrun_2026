! A table with 4 slots, and next to it the "next step" number.
program oob
  implicit none
  integer :: slot(4), step
  common /mem/ slot, step
  integer :: i, n
  character(8) :: a
  step = 1
  call get_command_argument(1, a); read(a,*) n
  do i = 1, n
    slot(i) = 99
  end do
  print *, 'wrote', n, 'items; step =', step
end program
