"""Artist/title brightness waveforms and their configuration metadata."""
import math

NAMES = ('Classic','Steady','Sine swell','Triangle','Ramp up','Ramp down','Square pulse','Soft square',
         'Breathing','Breath and hold','Heartbeat','Double beat','Triple beat','Staccato','Sparkle',
         'Candle','Wobble','Flutter','Tremolo','Narrow pulse','Gaussian glow','Pendulum','Ripple',
         'Bounce','Elastic','Four steps','Eight steps','Alternating beats','Slow rise and snap',
         'Fast rise and decay','Bell','Comet','Twin comet','Chirp','Swing','Pulse train','Notch',
         'Orbit','Pulse cluster','Firefly')
SHAPE_LABELS = {3:'Peak position',6:'Duty cycle',7:'Edge softness',8:'Breath curve',9:'Hold length',
                10:'Heartbeat width',11:'Beat separation',12:'Beat width',13:'Pulse width',14:'Sparkle density',
                15:'Flicker texture',16:'Wobble amount',17:'Flutter amount',18:'Tremolo depth',19:'Pulse width',
                20:'Glow width',21:'Swing curve',22:'Ripple amount',23:'Bounce decay',24:'Elasticity',
                25:'Step balance',26:'Step balance',27:'Alternating depth',28:'Rise curve',29:'Decay curve',
                30:'Bell width',31:'Tail length',32:'Tail length',33:'Chirp sweep',34:'Swing asymmetry',
                35:'Pulse count',36:'Notch width',37:'Orbit mix',38:'Cluster spacing',39:'Twinkle density'}


def catalog():
    return [{'value':i,'label':name,'controls':(['speed'] if i==0 else [] if i==1 else
            ['speed','depth']+(['shape'] if i in SHAPE_LABELS else [])),
             'shape_label':SHAPE_LABELS.get(i,'Shape')} for i,name in enumerate(NAMES)]


def wave(mode, phase, shape=50):
    p=float(phase)%1.0;s=max(0.,min(1.,float(shape)/100));t=math.tau*p
    pulse=lambda center,width:math.exp(-((p-center)/max(.008,width))**2)
    triangle=1-abs(2*p-1)
    if mode==0:v=.5+.5*math.sin(t)
    elif mode==1:v=1
    elif mode==2:v=.5-.5*math.cos(t)
    elif mode==3:
        peak=.1+.8*s;v=p/peak if p<peak else (1-p)/(1-peak)
    elif mode==4:v=p
    elif mode==5:v=1-p
    elif mode==6:v=float(p<.1+.8*s)
    elif mode==7:v=.5+.5*math.tanh(math.sin(t)*(1+12*(1-s)))
    elif mode==8:v=(.5-.5*math.cos(t))**(.4+3*s)
    elif mode==9:v=min(1.,triangle/(.2+.7*(1-s)))
    elif mode==10:v=pulse(.18,.025+.07*s)+.65*pulse(.37,.04+.04*s)
    elif mode==11:v=pulse(.25,.055)+.8*pulse(.42+.3*s,.055)
    elif mode==12:v=sum(a*pulse(c,.015+.065*s) for a,c in ((1,.16),(.8,.43),(.6,.71)))
    elif mode==13:v=float((p*5)%1<.05+.5*s)*(1-.4*p)
    elif mode==14:v=max(0.,math.sin(17*t)+.5*math.sin(31*t+.4)-(.2+.9*(1-s)))
    elif mode==15:v=.55+.2*math.sin(3*t)+.12*math.sin(7*t+1)+(.05+.07*s)*math.sin(19*t)
    elif mode==16:v=.5+.5*math.sin(t+(0.2+1.5*s)*math.sin(3*t))
    elif mode==17:v=(.5-.5*math.cos(t))*(1-(.1+.6*s)*(.5+.5*math.sin(9*t)))
    elif mode==18:v=.5+.5*math.sin(t)*(1-(.1+.8*s)*(.5+.5*math.cos(6*t)))
    elif mode==19:v=math.cos(math.pi*(p-.5))**(3+30*(1-s))
    elif mode==20:v=pulse(.5,.06+.25*s)
    elif mode==21:v=(.5+.5*math.sin(t))**(.25+2.5*s)
    elif mode==22:v=.5-.35*math.cos(t)+(.05+.14*s)*math.sin(5*t)
    elif mode==23:v=abs(math.sin(3*math.pi*p))*math.exp(-p*(.5+3*s))
    elif mode==24:v=.5-.5*math.cos(t)+(.05+.2*s)*math.sin(7*t)*(1-p)
    elif mode==25:v=math.floor(p*4)/3*(.7+.3*s)+(.3-.3*s)*triangle
    elif mode==26:v=math.floor((1-p)*8)/8*(.65+.35*s)+(.35-.35*s)*(.5-.5*math.cos(t))
    elif mode==27:v=(.5-.5*math.cos(2*t))*(1-(.1+.8*s)*(p>=.5))
    elif mode==28:v=p**(.3+4*s)
    elif mode==29:v=math.exp(-p*(1+9*s))
    elif mode==30:v=math.sin(math.pi*p)**(.6+7*s)
    elif mode==31:v=(1-p)**(.3+5*s)
    elif mode==32:v=(1-(p*2)%1)**(.6+5*s)*(.75+.25*math.cos(t))
    elif mode==33:v=.5+.5*math.sin(math.tau*(p+(1+5*s)*p*p))
    elif mode==34:v=.5+.5*math.sin(t+(.1+.9*s)*math.sin(t+.7))
    elif mode==35:v=.5-.5*math.cos(t*(2+round(6*s)))
    elif mode==36:v=1-pulse(.5,.025+.25*s)
    elif mode==37:v=.5+.3*math.sin(t)+(.05+.14*s)*math.cos(2*t+.9)
    elif mode==38:v=sum(a*pulse(.2+i*(.10+.15*s),.035) for i,a in enumerate((1,.7,.45)))
    elif mode==39:v=max(0.,math.sin(t*7+.5*math.sin(3*t)))*(.25+.75*math.sin(math.pi*p)**(.5+3*s))
    else:raise ValueError('Unknown title-throb algorithm')
    return max(0.,min(1.,v))


def settings_from_persisted(settings):
    values={}
    for target,prefix in (('artist','Artist'),('song','Song')):
        for field,default,maximum in (('type',0,39),('depth',65,100),('shape',50,100)):
            value=settings.get(prefix+'Throb'+field.title(),default)
            try:value=max(0,min(maximum,int(value)))
            except (TypeError,ValueError):value=default
            values[target+'_throb_'+field]=value
    return values


def persisted_snapshot(values):
    return {target.title()+'Throb'+field.title():int(values[target+'_throb_'+field])
            for target in ('artist','song') for field in ('type','depth','shape')}
