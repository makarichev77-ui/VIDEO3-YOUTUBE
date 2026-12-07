#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <io.h>
#include <emmintrin.h>
#include <vector>

struct Motion { float x=0, y=0; };
constexpr int Width=1080, Height=1920, Down=4, Step=12;
constexpr int SmallW=Width/Down, SmallH=Height/Down;
constexpr int Cols=(SmallW+Step-1)/Step+1, Rows=(SmallH+Step-1)/Step+1;
constexpr int YSize=Width*Height, Bytes=YSize*3/2;
using Frame=std::vector<unsigned char>;
using Field=std::vector<Motion>;

static Frame down(const Frame& im) {
    Frame small(SmallW*SmallH);
    for(int y=0; y<SmallH; ++y) {
        for(int x=0; x<SmallW; ++x) {
            unsigned sum=0;
            for(int j=0; j<Down; ++j) {
                const auto* p=&im[(y*Down+j)*Width+x*Down];
                sum+=p[0]+p[1]+p[2]+p[3];
            }
            small[y*SmallW+x]=static_cast<unsigned char>((sum+8)/16);
        }
    }
    return small;
}
static int error(const Frame& a, const Frame& b, int x, int y, int dx, int dy) {
    __m128i sum=_mm_setzero_si128();
    for(int j=-6;j<6;++j) {
        const auto* p=&a[(y+j)*SmallW+x-8];
        const auto* q=&b[(y+j+dy)*SmallW+x-8+dx];
        sum=_mm_add_epi64(sum,_mm_sad_epu8(_mm_loadu_si128((const __m128i*)p),_mm_loadu_si128((const __m128i*)q)));
    }
    return _mm_cvtsi128_si32(sum)+_mm_cvtsi128_si32(_mm_srli_si128(sum,8));
}
static Field estimate(const Frame& a, const Frame& b) {
    Field flow(Cols*Rows);
    for(int j=0;j<Rows;++j) for(int i=0;i<Cols;++i) {
        int x=std::clamp(i*Step,20,SmallW-21);
        int y=std::clamp(j*Step,18,SmallH-19);
        int bx=0,by=0,zero=error(a,b,x,y,0,0),best=zero;
        auto seek=[&](int cx,int cy,int scale,int range) {
            for(int sy=-range;sy<=range;++sy) for(int sx=-range;sx<=range;++sx) {
                const int dx=cx+sx*scale,dy=cy+sy*scale;
                if(abs(dx)>11 || abs(dy)>11) continue;
                const int v=error(a,b,x,y,dx,dy)+12*(abs(dx)+abs(dy));
                if(v<best) {best=v; bx=dx; by=dy;}
            }
        };
        seek(0,0,3,2);
        seek(bx,by,1,2);
        if(zero-best < 18)continue;
        float px=0,py=0;
        const int center=error(a,b,x,y,bx,by);
        const int lx=error(a,b,x,y,bx-1,by),rx=error(a,b,x,y,bx+1,by);
        const int ly=error(a,b,x,y,bx,by-1),ry=error(a,b,x,y,bx,by+1);
        if(lx+rx-2*center>24) px=std::clamp((lx-rx)/(2.f*(lx+rx-2*center)),-.5f,.5f);
        if(ly+ry-2*center>24) py=std::clamp((ly-ry)/(2.f*(ly+ry-2*center)),-.5f,.5f);
        flow[j*Cols+i]={Down*(bx+px),Down*(by+py)};
    }
    return flow;
}
static inline int fixed(float x) {return int(std::round(x*256));}
static inline int sample(const unsigned char* src,int width,int height,int x,int y) {
    x=std::clamp(x,0,(width-1)*256-1);y=std::clamp(y,0,(height-1)*256-1);
    const int ax=x&255,ay=y&255;
    const auto* p=src+(y>>8)*width+(x>>8);
    const int top=(p[0]<<8)+(p[1]-p[0])*ax;
    const int bot=(p[width]<<8)+(p[width+1]-p[width])*ax;
    return (top*(256-ay)+bot*ay+32768)>>16;
}
static inline Motion lerp(Motion a,Motion b,float t) {
    return {a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t};
}
static void warp_plane(const unsigned char* a,const unsigned char* b,unsigned char* out,
                       int width,int height,const Field& forward,const Field& backward,float t,int sub) {
    const int grid=Step*Down/sub;
    int base_weight=fixed(t);
    for(int y=0;y<height;++y) {
        const int row=y/grid;
        const float yr=(y%grid)/float(grid);
        for(int x0=0;x0<width;x0+=grid) {
            const int c=x0/grid, idx=row*Cols+c;
            Motion fa=lerp(forward[idx],forward[idx+Cols],yr);
            Motion fb=lerp(forward[idx+1],forward[idx+Cols+1],yr);
            Motion ba=lerp(backward[idx],backward[idx+Cols],yr);
            Motion bb=lerp(backward[idx+1],backward[idx+Cols+1],yr);
            const float sa=-t/sub,sb=-(1.f-t)/sub;
            const int fx=fixed(fa.x*sa),fy=fixed(fa.y*sa);
            const int bx=fixed(ba.x*sb),by=fixed(ba.y*sb);
            const int fdx=fixed((fb.x-fa.x)*sa/grid),fdy=fixed((fb.y-fa.y)*sa/grid);
            const int bdx=fixed((bb.x-ba.x)*sb/grid),bdy=fixed((bb.y-ba.y)*sb/grid);
            const int end=std::min(width,x0+grid);
            for(int x=x0;x<end;++x) {
                const int n=x-x0;
                const int av=sample(a,width,height,x*256+fx+n*fdx,y*256+fy+n*fdy);
                const int bv=sample(b,width,height,x*256+bx+n*bdx,y*256+by+n*bdy);
                int weight=base_weight;
                const int disagreement=abs(av-bv);
                // Across disocclusions choose the nearer source more strongly.
                if(disagreement>22)
                    weight+=((t<.5f ? -weight : 256-weight)*std::min(110,(disagreement-22)*2))/256;
                out[y*width+x]=static_cast<unsigned char>((av*(256-weight)+bv*weight+128)>>8);
            }
        }
    }
}
static bool interpolate(const Frame& a,const Frame& b,Frame& out,const Field& f,const Field& g,float t) {
    warp_plane(a.data(),b.data(),out.data(),Width,Height,f,g,t,1);
    for(int offset=YSize;offset<Bytes;offset+=YSize/4)
        warp_plane(a.data()+offset,b.data()+offset,out.data()+offset,Width/2,Height/2,f,g,t,2);
    return fwrite(out.data(),1,Bytes,stdout)==Bytes;
}
int main(int argc,char** argv) {
    if(argc!=4)return 2;
    const int count=atoi(argv[1]),step_num=atoi(argv[2]),step_den=atoi(argv[3]);
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    Frame src(Bytes),next(Bytes),out(Bytes);
    if(fread(src.data(),1,Bytes,stdin)!=Bytes)return 3;
    Frame reduced=down(src),reduced_next;
    int at=0;
    bool last=fread(next.data(),1,Bytes,stdin)!=Bytes;
    Field f,g;
    auto prepare=[&] {
        if(last)return;
        reduced_next=down(next);
        long difference=0;
        for(size_t i=0;i<reduced.size();i+=8) difference+=std::abs(reduced[i]-reduced_next[i]);
        if(difference>32*long(reduced.size()/8)) { f.clear();g.clear();return; }
        f=estimate(reduced,reduced_next);g=estimate(reduced_next,reduced);
    };
    prepare();
    for(int k=0;k<count;++k) {
        const int clock=k*step_num, index=clock/step_den;
        while(index>at && !last) {
            src.swap(next);reduced.swap(reduced_next);++at;
            last=fread(next.data(),1,Bytes,stdin)!=Bytes;
            prepare();
        }
        const float t=(clock%step_den)/float(step_den);
        if(last || t<.01f || f.empty()) {
            const Frame& chosen=(!last && t>=.5f) ? next : src;
            if(fwrite(chosen.data(),1,Bytes,stdout)!=Bytes)return 4;
        } else if(!interpolate(src,next,out,f,g,t)) return 4;
    }
    // Drain FFmpeg's output when the requested frame range ends before EOF.
    while(!last && fread(next.data(),1,Bytes,stdin)==Bytes) {}
    return fflush(stdout)==0 ? 0 : 4;
}
