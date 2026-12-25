#include <math.h>

int computed = 0;

double wind_chill(double celsius, double kmh) {
    double v = pow(kmh, 0.16);
    computed += 1;
    return 13.12 + 0.6215 * celsius - 11.37 * v + 0.3965 * celsius * v;
}
