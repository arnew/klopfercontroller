import neopixel
import adafruit_neopxl8
import adafruit_pixelbuf

try:
    from typing import Optional, Tuple, Union, Sequence

    ColorUnion = Union[int, Tuple[int, int, int], Tuple[int, int, int, int]]
except ImportError:
    pass



class Crate():
    def __init__(self, args):
        #print(args)
        if any(len(a) != len(args[0]) for a in args):
            raise ValueError("All rows in crate must be of the same length") 
        self._width = len(args[0])
        self._height = len(args)
        for i, row in enumerate(args):
            for j, x in enumerate(row):
                if x == 0:
                    self._origin = (i,j)
        self._arrangement = args
        #print(self)

    def __getitem__(self, tup):
        x,y = tup
        return self._arrangement[y][x]

    def __repr__(self):
        return f"<Crate width:{self._width} height:{self._height}>"

    def __str__(self):
        return f"Crate: [{self._width}x{self._height}]@({self._origin})"

    def __eq__(self, other): 
        if not isinstance(other, Crate):
            # don't attempt to compare against unrelated types
            return NotImplemented

        return self._width == other._width and self._height == other._height


#class Orientation(Enum):
#    RL = 0 # right to left
#    LR = 1 # left to right
#    TD = 2 # top to bottom
#    BU = 3 # bototm to top

class Matrix():

    def __init__(self,crates, matrix, pixel_pin):
        print(crates, matrix)
        first_crate = crates[0][0]
 #       print(first_crate)
        if(any(not first_crate == c  for strand in crates for c in strand)):
            raise ValueError("All Crates must be of same width and height")
        self._crates = crates
        box_lenght = first_crate._width * first_crate._height
        strand_length = len(crates[0])*box_lenght

        if any(len(row) != len(matrix[0]) for row in matrix):
            raise ValueError("All rows in matrix must be of the same length") 
        
        self._matrix_width = first_crate._width * len(matrix[0])
        self._matrix_height = first_crate._height * len(matrix)

#        print(self)
        self._mapping = [None] * self._matrix_height * self._matrix_width
        for j in range(self._matrix_height):
            for i in range(self._matrix_width):
                _x,_y = (int(i/first_crate._width),int(j/first_crate._height))
                x,y = matrix[_y][_x]
                o,u = (int(i%first_crate._width),int(j%first_crate._height))
                crate = self._crates[y][x]
                bottle = crate[o,u]
                index = j * self._matrix_width + i
                offset = x * strand_length + y * box_lenght + bottle

                print(f"{index}: position: {j},{i} crate: {_y},{_x} strand: {x},{y} position: {u},{o} aka {bottle} = {offset}")
                self._mapping[ index ] = offset
        if len(self._mapping) != len(set(self._mapping)):
            ValueError("Calculated Mapping not unique")

        print(len(self._mapping), len(matrix))
        self._pixels = adafruit_neopxl8.NeoPxl8(pixel_pin, n=len(self._mapping), num_strands=len(matrix), auto_write=False)
        pass
    
    def __str__(self):
        return f"Matrix: [{self._matrix_width}x{self._matrix_height}]"
    
    def __setitem__(
        self, index: Union[int, slice], val: Union[ColorUnion, Sequence[ColorUnion]]
    ):
        lookup = self._mapping[index]
#        lookup = index
#        print(f"{index} is {lookup} for walue {val}")
        self._pixels[lookup] = val

    def fill(self, color: ColorUnion):
        self._pixels.fill(color)

    def show(self):
        return self._pixels.show()
    
Klopferlight_BL = Crate([
    [16,17,18,19],
    [15,14,13,12],
    [8,9,10,11],
    [7,6,5,4],
    [0,1,2,3]]
)
Klopferlight_TL = Crate([
    [0,7,8,15,16],
    [1,6,9,14,17],
    [2,5,10,13,18],
    [3,4,11,12,19]
])
Klopferlight_TR = Crate([
    [3,2,1,0],
    [4,5,6,7],
    [11,10,9,8],
    [12,13,14,15],
    [19,18,17,16]
])
Klopferlight_BR = Crate([
    [19,12,11,4,3],
    [18,13,10,5,2],
    [17,14,9,6,1],
    [16,15,8,7,0]
])
