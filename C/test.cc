#include <iostream>

using namespace std;

class Shape
{
  public:
    void setWidth(int w) { width = w; }
    void setHeight(int h) { height = h; }

  protected:
    int width;
    int height;
};

class PaintCost
{
  public:
    virtual int getCost(int area) { return area * 70; }
};

class Rectangle
  : public Shape
  , public PaintCost
{
  public:
    int getArea() { return (width * height); }
    int getCost(int area) override { return area * 70; }
};

int
main()
{
    Rectangle rct;

    rct.setHeight(20);
    rct.setWidth(10);
    std::cout << "The area is " << rct.getArea() << " ";
    std::cout << "The cost is " << rct.getCost(rct.getArea()) << " ";

    return 0;
}